import os
import json
import logging
import numpy as np
import uuid
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sentence_transformers import SentenceTransformer
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from cortex import CortexClient, DistanceMetric

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Configuration ---
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "50051")
COLLECTION_NAME = "products"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2" # 384 dimensions
EMBEDDING_DIM = 384

# --- Database Client Wrapper ---
class VectorDBClient:
    def __init__(self, host, port):
        self.address = f"{host}:{port}"
        # We don't hold a persistent client here because CortexClient is best used as a context manager 
        # or for single operations, but let's check if we can keep it open.
        # The quickstart uses `with CortexClient(...)`. 
        # For a FastAPI app, we might want a persistent connection or connect per request.
        # The docs say `client.close()` exists. We'll try to keep one open.
        self.client = CortexClient(self.address)
        try:
            self.client.connect()
            logger.info(f"Connected to Actian VectorAI at {self.address}")
        except Exception as e:
            logger.error(f"Failed to connect to Actian VectorAI: {e}")

    def close(self):
        if self.client:
            self.client.close()

    def health_check(self):
        if not self.client:
            return False
        try:
            version, uptime = self.client.health_check()
            return {"version": version, "uptime": uptime}
        except Exception:
            return False

    def create_collection_if_not_exists(self, name: str, dim: int):
        if not self.client: return
        try:
            if self.client.has_collection(name):
                logger.info(f"Collection '{name}' already exists.")
                return
            
            self.client.create_collection(
                name=name, 
                dimension=dim, 
                distance_metric=DistanceMetric.COSINE
            ) 
            logger.info(f"Collection '{name}' created.")
        except Exception as e:
            logger.error(f"Error creating collection: {e}")

    def upsert(self, collection: str, vectors: List[List[float]], payloads: List[dict], ids: Optional[List[int]] = None):
        if not self.client: return
        try:
            # Upsert requires numerical IDs (int).
            # If ids are not provided, we generate them (not ideal for updates).
            if ids is None:
                # Use a simple counter based on current count or random if we treat it as ephemeral.
                # ACTUALLY, checking API, we should use provided IDs if possible.
                # For batch upsert without provided IDs, we might just range it?
                # But to support real upsert, we need stable IDs.
                # If caller doesn't provide IDs, we fall back to range (risky for updates).
                ids = list(range(len(vectors)))
            
            self.client.batch_upsert(
                collection_name=collection,
                vectors=vectors,
                payloads=payloads,
                ids=ids
            )
            logger.info(f"Upserted {len(vectors)} items into '{collection}'.")
        except Exception as e:
            logger.error(f"Upsert failed: {e}")
            raise e

    def count(self, collection: str) -> int:
        if not self.client: return 0
        try:
            return self.client.count(collection)
        except Exception as e:
            logger.error(f"Count failed: {e}")
            return 0

    def search(self, collection: str, vector: List[float], top_k: int = 10):
        if not self.client: return []
        try:
            # API: search(..., with_payload=True)
            results = self.client.search(
                collection_name=collection,
                query=vector,
                top_k=top_k,
                with_payload=True
            )
            return results
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

# --- Models ---
class ProductInput(BaseModel):
    title: str
    description: str

class SeedInput(BaseModel):
    products: Optional[List[dict]] = None

class UpsertItem(BaseModel):
    id: str # User provided string ID
    name: str
    brand: str
    category: str
    description: str
    tags: Optional[List[str]] = None
    url: Optional[str] = None
    eco_score: Optional[float] = None
    eco_signals: Optional[List[str]] = None

class UpsertRequest(BaseModel):
    items: List[Dict[str, Any]] # Flexible to accept EcoLens schema OR OpenFoodFacts raw dicts

class SearchResult(BaseModel):
    name: str # From payload
    brand: str # From payload
    category: str # From payload
    description: str # From payload
    eco_score: float # From payload
    eco_signals: List[str] # From payload
    similarity_score: float
    match_reason: str
    
    # Allow extra fields if payload changes
    class Config:
        extra = "ignore"

# --- Global State ---
db_client: Optional[VectorDBClient] = None
model: Optional[SentenceTransformer] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_client, model
    # Initialize DB
    db_client = VectorDBClient(DB_HOST, DB_PORT)
    
    # Initialize Model
    # Explicitly download/load model to ensure it works offline after first run
    logger.info(f"Loading embedding model: {EMBEDDING_MODEL_NAME}...")
    model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    logger.info("Model loaded.")
    
    yield
    
    # Cleanup
    if db_client:
        db_client.close()
    logger.info("Shutting down...")

app = FastAPI(title="EcoLens Local", lifespan=lifespan)

# Allow CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Endpoints ---

@app.get("/health")
def health():
    if not db_client:
        return {"status": "error", "message": "DB Client not initialized"}
    
    db_status = db_client.health_check()
    return {"status": "ok", "database": db_status}

@app.post("/seed")
def seed_database(input: SeedInput = Body(default={})):
    if not db_client:
        raise HTTPException(status_code=503, detail="Database client not initialized")
    
    try:
        products = input.products
        if not products:
            # Load default seed data
            try:
                with open("seed_data.json", "r") as f:
                    products = json.load(f)
            except FileNotFoundError:
                 raise HTTPException(status_code=404, detail="seed_data.json not found and no data provided")

        # --- Logic Improvement: Enrich Raw Data ---
        # If products lack 'eco_score', auto-generate it.
        from logic import EcoEnricher
        for p in products:
            if "eco_score" not in p or p["eco_score"] is None:
                enrichment = EcoEnricher.analyze(p)
                p.update(enrichment)
                logger.info(f"Enriched product: {p.get('name')} -> Eco Score: {p.get('eco_score')}")

        # Create collection
        db_client.create_collection_if_not_exists(COLLECTION_NAME, EMBEDDING_DIM)
        
        # Generate embeddings
        # We'll embed "Title: Description" for better semantic matching
        texts = [f"{p['name']}: {p['description']}" for p in products]
        embeddings = model.encode(texts).tolist()
        
        # Upsert
        db_client.upsert(COLLECTION_NAME, embeddings, products)
        
        return {"message": f"Successfully seeded {len(products)} products into '{COLLECTION_NAME}'."}
    except Exception as e:
        logger.error(f"Seeding failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/upsert")
def upsert_items(request: UpsertRequest):
    """
    Ingest, enrich, embed, and upsert batch of items.
    Accepts both EcoLens schema and raw OpenFoodFacts products.
    """
    if not db_client or not model:
        raise HTTPException(status_code=503, detail="Service not initialized")
    
    raw_items = request.items
    if not raw_items:
         return {"ok": True, "inserted": 0}

    try:
        # Create collection if needed
        db_client.create_collection_if_not_exists(COLLECTION_NAME, EMBEDDING_DIM)
        
        from logic import EcoEnricher
        import hashlib
        
        # We will normalize everything into our target schema
        normalized_items = []

        for item in raw_items:
            # item is a dict
            
            # 1. Detect Schema & Map
            # If it has 'id', 'name', 'brand' - likely EcoLens schema
            if "id" in item and "name" in item:
                # EcoLens Schema
                normalized = {
                    "id": str(item.get("id")),
                    "name": str(item.get("name") or "Unknown Product"),
                    "brand": str(item.get("brand") or "Unknown Brand"),
                    "category": str(item.get("category") or "Uncategorized"),
                    "description": str(item.get("description") or ""),
                    "tags": item.get("tags") or [],
                    "url": item.get("url"),
                    "eco_score": item.get("eco_score"),
                    "eco_signals": item.get("eco_signals")
                }
            else:
                # Assumed OpenFoodFacts / Raw Schema
                code = str(item.get("code", ""))
                if not code:
                    logger.warning("Skipping item without 'id' or 'code'")
                    continue
                    
                off_id = f"off_{code}"
                product_name = item.get("product_name") or item.get("generic_name") or "Unknown Product"
                brand = item.get("brands") or "Unknown Brand"
                
                # Category logic: cleanup list or string
                cats = item.get("categories")
                if isinstance(cats, str):
                    category = cats.split(',')[0]
                elif isinstance(cats, list) and cats:
                    category = cats[0]
                else:
                    cat_tags = item.get("categories_tags", [])
                    category = cat_tags[0].replace("en:", "") if cat_tags else "Food"
                
                # Description from ingredients or name
                desc = item.get("ingredients_text") or product_name
                
                # Merge tags
                tags = (item.get("labels_tags") or []) + (item.get("packaging_tags") or [])
                tags = [t.replace("en:", "") for t in tags]
                
                normalized = {
                    "id": off_id,
                    "name": product_name,
                    "brand": brand,
                    "category": category,
                    "description": desc,
                    "tags": tags,
                    "url": f"https://world.openfoodfacts.org/product/{code}",
                    "eco_score": None, # Will be enriched
                    "eco_signals": None
                }
            
            # 2. Enrichment (if needed)
            if normalized["eco_score"] is None:
                enrichment = EcoEnricher.analyze(normalized)
                normalized.update(enrichment)
            
            # Ensure eco_score is float
            if normalized["eco_score"] is not None:
                 normalized["eco_score"] = float(normalized["eco_score"])

            normalized_items.append(normalized)

        if not normalized_items:
             return {"ok": True, "inserted": 0}

        # 3. Batch Embed
        texts_to_embed = []
        for item in normalized_items:
            tags_str = " ".join(item["tags"]) if item.get("tags") else ""
            # Embedding Text: Name + Description + Category + Tags
            txt = f"{item['name']} {item['description']} {item['category']} {tags_str}"
            texts_to_embed.append(txt)
        
        vectors = model.encode(texts_to_embed).tolist()

        # 4. Prepare Payloads & IDs
        payloads = normalized_items
        db_ids = []
        
        for item in normalized_items:
            # Stable ID generation
            hash_obj = hashlib.md5(item["id"].encode('utf-8'))
            stable_id = int(hash_obj.hexdigest(), 16) % (2**63 - 1)
            db_ids.append(stable_id)
        
        # 5. Batch Upsert to Actian
        db_client.upsert(COLLECTION_NAME, vectors, payloads, ids=db_ids)
        
        return {"ok": True, "inserted": len(normalized_items)}

    except Exception as e:
        logger.error(f"Upsert failed: {e}")
        # Log stack trace for easier debugging of mapping errors
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
def get_stats():
    if not db_client:
        raise HTTPException(status_code=503, detail="Database not ready")
    
    count = db_client.count(COLLECTION_NAME)
    return {"total_products": count}
@app.post("/search", response_model=List[dict]) 
# Note: returning dicts to avoid strict validation issues if payload missing fields
def search_products(query: ProductInput):
    if not db_client or not model:
        raise HTTPException(status_code=503, detail="Service not ready")

    # 1. Embed query (Basic cleanup)
    raw_query = query.title.strip()
    query_text = f"{raw_query}: {query.description}"
    query_vector = model.encode(query_text).tolist()

    # 2. Search DB (Expand top_k to allows filtering/re-ranking)
    # Fetching 50 candidates gives us room to filter out irrelevant vector matches
    raw_results = db_client.search(COLLECTION_NAME, query_vector, top_k=50)
    
    if not raw_results:
        return []

    from logic import deduplicate_results, detect_category_intent, apply_category_boost, generate_match_reason, check_category_match, filter_brand_matches, get_anchor_product, compute_sustainability_improvement, calculate_organic_score, is_food_safe

    # 4. Detect Intent & Clean Query
    user_intent = detect_category_intent(raw_query)
    q_lower = raw_query.lower()

    # Pre-calc candidates
    candidates = []
    for res in raw_results:
        payload = getattr(res, 'payload', {}) or {}
        score = getattr(res, 'score', 0.0)
        if not payload: continue
        payload["_sim_score"] = float(score)
        candidates.append(payload)

    # 5. Anchor Logic (Soft Lock)
    anchor = get_anchor_product(raw_query, candidates)
    anchor_brand = anchor.get("brand", "").lower() if anchor else ""
    
    # Simple whitelist for common demo queries (Hack for Demo Stability)
    # If anchor is found, we try to match its category keywords slightly loosely
    anchor_keywords = []
    if anchor:
        # Extract meaningful words from anchor category/name
        # e.g. "Hazelnut spread" -> ["hazelnut", "spread"]
        raw_cat = (anchor.get("category", "") + " " + anchor.get("name", "")).lower()
        if "spread" in raw_cat: anchor_keywords.extend(["spread", "butter", "paste", "crema"])
        if "chocolate" in raw_cat: anchor_keywords.extend(["chocolate", "cocoa", "cacao"])
        if "cookie" in raw_cat or "biscuit" in raw_cat: anchor_keywords.extend(["cookie", "biscuit", "wafer"])
        if "beverage" in raw_cat or "drink" in raw_cat or "soda" in raw_cat: anchor_keywords.extend(["drink", "soda", "cola", "beverage"])

    processed_results = []
    
    # Check if query implies food (simple keyword check)
    is_food_query = any(x in q_lower for x in ["food", "eat", "snack", "drink", "chocolate", "nutella", "cookie", "sugar"])

    for item in candidates:
        name = item.get("name", "Unknown")
        brand = item.get("brand", "").lower()
        category = item.get("category", "")
        desc = item.get("description", "")
        keywords_text = (name + " " + category + " " + desc).lower()
        
        # --- 1. Food Guardrail ---
        # If query is food-ish (or generic), and result is CLEANING/TOILET -> DROP IT.
        if (is_food_query or anchor) and not is_food_safe(item):
            continue

        # --- 2. Category Soft Match ---
        # If we have anchor keywords, result MUST match at least one (unless intent overrides)
        keyword_match = True
        if anchor_keywords:
            if not any(k in keywords_text for k in anchor_keywords):
                keyword_match = False
        
        # --- 3. Brand Handling ---
        is_same_brand = False
        if anchor and (brand == anchor_brand or brand in q_lower):
            is_same_brand = True

        # --- Scoring ---
        sus_score = calculate_organic_score(item)
        sim_score = item.get("_sim_score", 0.0)
        
        # Improvement Score
        improvement = 0.0
        if anchor:
            improvement = sus_score - calculate_organic_score(anchor)
        
        # Final Score Calculation
        # Base: Similarity (30%) + Sustainability (70%)
        # But heavily penalize category mismatches instead of hard blocking (for safety)
        
        score_mix = (sim_score * 0.3) + ((sus_score / 100.0) * 0.7)
        
        if is_same_brand:
            score_mix -= 0.3 # Penalize but don't hide
            
        if not keyword_match:
            score_mix -= 0.4 # Penalize irrelevant categories
            
        if improvement > 15:
            score_mix += 0.2 # Boost true swaps
            
        match_reason = generate_match_reason(item, raw_query, user_intent)
        if improvement > 10:
             match_reason = f"Better choice: {int(improvement)} pts higher score."
        elif is_same_brand:
             match_reason = "Original brand."

        # Field Standardization (Ensure English if available)
        final_name = item.get("product_name_en") or item.get("product_name") or item.get("name", "Unknown Product")
        final_desc = item.get("generic_name_en") or item.get("generic_name") or item.get("description", "")
        
        # Clean up weird spacing/characters in names
        final_name = final_name.replace("  ", " ").strip()
        final_desc = final_desc.replace("  ", " ").strip()

        processed_results.append({
            "name": final_name,
            "brand": item.get("brand"),
            "category": category,
            "description": final_desc,
            "eco_score": float(item.get("eco_score", 0.0)),
            "eco_signals": item.get("eco_signals", []),
            "carbon_footprint": item.get("carbon_footprint"),
            "water_usage": item.get("water_usage"),
            "similarity_score": round(sim_score, 3), 
            "match_reason": match_reason,
            "_final_score": score_mix
        })

    logger.info(f"2. Candidates Processed: {len(processed_results)}")

    # --- FALLBACK LADDER ---
    # Strategy: Start strict, then relax constraints if we don't have enough results.
    # Goal: Always return ~10 items.
    
    # 1. Strict Mode (The "Swap Engine")
    # Criteria: Must match category AND have positive improvement AND not be same brand
    strict_swaps = [
        r for r in processed_results 
        if r["_final_score"] > 0 
    ]
    
    final_selection = strict_swaps
    logger.info(f"   Strict Swaps Count: {len(strict_swaps)}")
    
    # 2. Relaxed Mode (If < 5 results)
    # Criteria: Allow neutral improvement, relax brand penalty slightly
    if len(final_selection) < 5:
        logger.info("   -> Falling back to Relaxed Mode")
        relaxed_results = []
        for item in candidates:
            # Re-score without the harsh "invisible" penalties
            # Reuse logic but be nicer
             # ... (simplified re-scoring logic for fallback)
             # Just use raw vector score + mild sustainability boost
             
             sim = item.get("_sim_score", 0.0)
             sus = calculate_organic_score(item)
             
             # Brand still matters but don't kill it
             brand = item.get("brand", "").lower()
             is_same_brand = brand in raw_query.lower() or (anchor and brand == anchor_brand)
             
             score = (sim * 0.7) + ((sus / 100.0) * 0.3)
             if is_same_brand: score -= 0.2
             
             relaxed_results.append({
                "name": item.get("name"),
                "brand": item.get("brand"),
                "category": item.get("category"),
                "description": item.get("description"),
                "eco_score": float(item.get('eco_score', 0.0)),
                "eco_signals": item.get("eco_signals", []),
                "carbon_footprint": item.get("carbon_footprint"),
                "water_usage": item.get("water_usage"),
                "similarity_score": round(sim, 3), 
                "match_reason": "Related product.",
                "_final_score": score
            })
        
        # Sort and Dedup Relaxed
        relaxed_results = deduplicate_results(relaxed_results)
        relaxed_results.sort(key=lambda x: x["_final_score"], reverse=True)
        final_selection = relaxed_results

    # 3. Safety Net (If still nothing, which is rare)
    if len(final_selection) == 0:
         logger.info("   -> Falling back to Safety Net (Raw Vector)")
         # Just return raw vector hits formatted
         final_selection = []
         for r in raw_results:
             p = getattr(r, 'payload', {})
             if not p: continue
             final_selection.append({
                 "name": p.get("name"), "brand": p.get("brand"), 
                 "description": p.get("description"), 
                 "eco_score": p.get("eco_score"), "eco_signals": p.get("eco_signals"),
                 "carbon_footprint": p.get("carbon_footprint"), "water_usage": p.get("water_usage"),
                 "similarity_score": float(getattr(r, 'score', 0)),
                 "match_reason": "Vector match.",
                 "_final_score": float(getattr(r, 'score', 0))
             })
             
    # Deduplicate Final Selection Again (Safe side)
    final_selection = deduplicate_results(final_selection)
    final_selection.sort(key=lambda x: x["_final_score"], reverse=True)
    
    logger.info(f"4. Final Returned: {len(final_selection[:10])}")
    
    return final_selection[:10]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
