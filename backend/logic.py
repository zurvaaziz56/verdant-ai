import re
from typing import List, Dict, Any

class EcoEnricher:
    """
    Derives eco-scores and signals from product text using rule-based keyword analysis.
    Useful for enriching raw catalogs that lack explicit sustainability metadata.
    """
    
    POSITIVE_SIGNALS = {
        "biodegradable": 2.0, "compostable": 2.0, "plastic-free": 2.5,
        "organic": 1.5, "recycled": 1.5, "upcycled": 2.0,
        "refillable": 2.0, "reusable": 1.5, "zero waste": 2.5,
        "plant-based": 1.5, "vegan": 1.0, "cruelty-free": 1.0,
        "gots": 2.0, "fair trade": 1.5, "energy efficient": 1.0,
        "solar": 1.5, "bpe-free": 0.5, "natural": 0.5,
        "sustainable": 0.5, "eco-friendly": 0.5
    }

    NEGATIVE_SIGNALS = {
        "disposable": -2.0, "single-use": -2.5, "plastic": -1.5,
        "synthetic": -1.0, "chemical": -1.0, "bleach": -1.0,
        "polyester": -0.5, "nylon": -0.5, "mass produced": -1.0,
        "conventional": -0.5
    }

    INGREDIENT_IMPACT = {
        "beef": {"c": 80, "w": 90},
        "lamb": {"c": 85, "w": 85},
        "cheese": {"c": 60, "w": 70},
        "dairy": {"c": 50, "w": 60},
        "milk": {"c": 50, "w": 60},
        "butter": {"c": 50, "w": 60},
        "pork": {"c": 40, "w": 50},
        "chicken": {"c": 35, "w": 40},
        "fish": {"c": 30, "w": 20},
        "palm oil": {"c": 65, "w": 50},
        "cocoa": {"c": 50, "w": 80}, # Water intensive
        "chocolate": {"c": 50, "w": 80},
        "almond": {"c": 20, "w": 90}, # Very water intensive
        "coffee": {"c": 40, "w": 70},
        "egg": {"c": 30, "w": 40},
        "rice": {"c": 25, "w": 60},
        "sugar": {"c": 20, "w": 30},
        "vegetable": {"c": 10, "w": 20},
        "fruit": {"c": 10, "w": 20},
        "grain": {"c": 15, "w": 15},
        "oat": {"c": 10, "w": 15},
        "soy": {"c": 15, "w": 10},
        "plastic": {"c": 20, "w": 5} # Packaging material
    }

    @classmethod
    def analyze(cls, product: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyzes a product using OpenFoodFacts data to generate realistic Eco/Carbon/Water metrics.
        """
        # 1. Gather Data Points
        name = product.get("name", "").lower()
        desc = product.get("description", "").lower() 
        ingredients = (product.get("ingredients_text") or "").lower()
        off_tags = (product.get("tags") or [])
        full_text = f"{name} {desc} {ingredients} {' '.join(off_tags)}"
        
        # 2. Base Eco Score from OFF (if available)
        # Convert A-E to 0-10
        off_grade = product.get("ecoscore_grade") # sometimes in payload
        if not off_grade and "en:ecoscore-grade-a" in off_tags: off_grade = "a"
        
        base_score = 5.0
        if off_grade:
            grade_map = {"a": 9.0, "b": 7.5, "c": 5.0, "d": 3.0, "e": 1.5}
            base_score = grade_map.get(off_grade.lower(), 5.0)
            
        # 3. Ingredient Impact Modeling (Carbon & Water Indices 0-100)
        c_index = 20 # Baseline for processed goods
        w_index = 20
        
        found_ingredients = []
        for ing, impacts in cls.INGREDIENT_IMPACT.items():
            if ing in full_text:
                c_index = max(c_index, impacts["c"])
                w_index = max(w_index, impacts["w"])
                found_ingredients.append(ing)
                
        # 4. Refine Signals & Adjust Score
        signals = set()
        
        # Positive Signals
        for word, val in cls.POSITIVE_SIGNALS.items():
            if word in full_text:
                base_score += 0.5 # Small boost on top of base
                signals.add(word.replace("-", " ").title())
                # Good practices lower impact slightly
                c_index -= 5
                w_index -= 5

        # Negative Signals
        for word, val in cls.NEGATIVE_SIGNALS.items():
            if word in full_text:
                if word == "plastic" and "recycled plastic" in full_text: continue
                base_score -= 0.5
                signals.add(word.replace("-", " ").title())
                c_index += 5
                
        # 5. Packaging Impact (from tags)
        if any("plastic" in t for t in off_tags) or "plastic" in full_text:
            c_index += 10
            signals.add("Plastic Packaging")
        elif any("glass" in t for t in off_tags) or "glass" in full_text:
            c_index += 5 # Glass is heavy transporting
            signals.add("Glass Packaging")
            
        # 6. Origin Impact (Heuristic)
        if any("manufactured-in" in t for t in off_tags):
            # If we had user location, we'd calc distance. 
            # For now, imported tropicals get a transport penalty.
            if "cocoa" in full_text or "coffee" in full_text or "palm" in full_text:
                c_index += 10
        
        # Clamp Values
        base_score = max(0.0, min(10.0, base_score))
        c_index = max(0, min(100, c_index))
        w_index = max(0, min(100, w_index))
        
        return {
            "eco_score": round(base_score, 1),
            "eco_signals": list(signals),
            "carbon_footprint": round(c_index, 0), # Now an Index 0-100
            "water_usage": int(w_index) # Now an Index 0-100
        }

def deduplicate_results(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Collapses variants of the same product (e.g., 'EcoSoap Lemon', 'EcoSoap Mint')
    into a single entry, keeping the highest-ranked one.
    """
    
    # Common variant terms to strip for base name normalization
    variant_terms = [
        "lavender", "unscented", "lemon", "eucalyptus", "fresh rain", "citrus",
        "mint", "ocean", "berry", "tropical", "tea tree", "charcoal",
        "blue", "green", "white", "black", "natural", "original",
        "family pack", "travel size", "bulk refill", "starter kit",
        "(", ")", "-", "pack", "set", "refill"
    ]
    
    grouped = {} # sig -> best_item
    
    for item in results:
        brand = str(item.get("brand", "")).lower().strip()
        name = str(item.get("name", "")).lower()
        
        # Normalize name: remove variant terms to find base product
        base_name = name
        for term in variant_terms:
            base_name = base_name.replace(term, "")
        
        # Clean up extra spaces
        base_name = " ".join(base_name.split())
        
        # Create signature: Brand + normalized Base Name
        sig = f"{brand}|{base_name}"
        
        current_best = grouped.get(sig)
        
        if not current_best:
            grouped[sig] = item
        else:
            # Keep the one with higher final score (if available) or eco score
            score_curr = item.get("_final_score", item.get("similarity_score", 0))
            score_best = current_best.get("_final_score", current_best.get("similarity_score", 0))
            
            if score_curr > score_best:
                grouped[sig] = item
                
    return list(grouped.values())

def filter_brand_matches(results: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
    """
    If the user searches for a specific brand (e.g., 'Nutella'), exclude that brand from top results
    to prioritize *alternatives*.
    """
    q_lower = query.lower()
    
    # 1. Detect if query is likely a brand name
    # Heuristic: if a result's brand name is contained in the query
    detected_brand = None
    for item in results:
        brand = str(item.get("brand", "")).lower().strip()
        if brand and brand in q_lower:
            detected_brand = brand
            break
            
    if not detected_brand:
        return results
        
    # 2. Separate into "Alternatives" and "Same Brand"
    alternatives = []
    same_brand = []
    
    for item in results:
        brand = str(item.get("brand", "")).lower().strip()
        if brand and brand == detected_brand:
            same_brand.append(item)
        else:
            alternatives.append(item)
            
    # 3. Return Alternatives first, then the original brand at the bottom (or filtered out)
    # We want to show swaps, so swaps come first.
    return alternatives + same_brand

    return max(0.0, min(1.0, score))

def calculate_organic_score(item: Dict[str, Any]) -> float:
    """
    Computes a grounded 0-100 sustainability score using only real OFF fields.
    """
    score = 50.0 # Baseline
    tags = item.get("tags", [])
    text = (item.get("description", "") + " " + " ".join(tags)).lower()
    
    # 1. Eco-Score (Official)
    # grade = item.get("eco_score") # This field in our schema stores the enriched score. 
                                    # But let's check for raw 'a', 'b' etc if we stored it raw.
    # We'll use our internal enriched score which respects OFF grade if present.
    base_eco = item.get("eco_score", 5.0) # 0-10
    score = base_eco * 10.0 # Scale to 0-100 base
    
    # 2. Nutri-Score / Health Proxy
    # OFF often gives us nutri-score. If 'nutriscore_grade_a' in tags -> boost
    if "en:nutriscore-grade-a" in tags: score += 10
    elif "en:nutriscore-grade-b" in tags: score += 5
    elif "en:nutriscore-grade-d" in tags: score -= 5
    elif "en:nutriscore-grade-e" in tags: score -= 10
    
    # 3. Processing / NOVA (NOVA 4 = Ultra processed)
    if "en:nova-group-4" in tags: score -= 15
    elif "en:nova-group-1" in tags: score += 10
    
    # 4. Ingredients / Palm Oil
    if "palm oil" in text and "certified" not in text: score -= 20
    if "palm oil free" in text: score += 15
    
    # 5. Positive Labels
    if "organic" in text or "en:organic" in tags: score += 10
    if "fair trade" in text or "en:fair-trade" in tags: score += 10
    
    return max(0.0, min(100.0, score))


def get_anchor_product(query: str, candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Identifies the 'anchor' product the user is likely searching for.
    Logic: Best vector match that also contains the query term in its name/brand.
    """
    q_lower = query.lower()
    best_anchor = None
    best_score = -1.0
    
    for item in candidates:
        name = item.get("name", "").lower()
        brand = item.get("brand", "").lower()
        
        # Must actully match the query text to be an anchor
        if q_lower in name or q_lower in brand:
            sim = item.get("_sim_score", 0) # Raw vector score
            if sim > best_score:
                best_score = sim
                best_anchor = item
                
    return best_anchor

def compute_sustainability_improvement(candidate: Dict[str, Any], anchor: Dict[str, Any]) -> float:
    """
    Returns positive delta if candidate is greener than anchor.
    """
    c_score = calculate_organic_score(candidate)
    a_score = calculate_organic_score(anchor)
    return c_score - a_score

def is_food_safe(item: Dict[str, Any]) -> bool:
    """
    Returns False if item is clearly non-food (cleaning, household, etc)
    when we are likely searching for food.
    """
    # Explicit blacklist of categories/tags that should NEVER appear in food swaps
    blacklist = [
        "cleaning", "detergent", "soap", "shampoo", "toilet", "paper", "tissue", 
        "laundry", "wash", "cosmetic", "skin", "body", "hair", "cleaner", "scrub",
        "dish", "battery", "cable", "phone", "wear", "shirt", "pant"
    ]
    
    # Check category and tags
    check_text = (item.get("category", "") + " " + " ".join(item.get("tags", []))).lower()
    
    for ban in blacklist:
        if ban in check_text:
            return False
            
    return True

def detect_category_intent(query: str) -> str:
    """
    Identifies the likely product category from the search query.
    """
    q = query.lower()
    
    category_map = {
        "Cleaning": ["soap", "detergent", "clean", "scrub", "dish", "wash", "laundry", "tablet", "concentrate"],
        "Personal Care": ["tooth", "brush", "shampoo", "body", "deodorant", "hair", "skin", "care", "paste", "floss"],
        "Apparel": ["shirt", "sock", "jean", "pant", "wear", "cloth", "fabric", "shoe", "sneaker", "cotton", "wool"],
        "Kitchen": ["bottle", "cup", "mug", "storage", "container", "utensil", "fork", "spoon", "straw"],
        "Electronics": ["phone", "case", "charger", "battery", "power", "cable"],
        "Coffee": ["coffee", "espresso", "latte", "bean", "roast", "brew", "mount", "cafe", "caffeine", "java", "coffeee"],
        "Beverage": ["water", "juice", "soda", "drink", "tea", "kombucha", "bottle", "liquid"],
        "Snack": ["cookie", "bar", "chip", "nack", "chocolate", "candy", "sweet", "oreo", "biscuit", "cracker"],
        "Food": ["pasta", "sauce", "oil", "rice", "grain", "meal", "food", "eat", "organic"]
    }
    
    # Priority check: specific categories first
    priority_cats = ["Coffee", "Snack", "Cleaning", "Personal Care"]
    for cat in priority_cats:
        keywords = category_map.get(cat, [])
        if any(k in q for k in keywords):
            return cat
            
    for cat, keywords in category_map.items():
        if cat in priority_cats: continue
        if any(k in q for k in keywords):
            return cat
            
    return None

def generate_match_reason(item: Dict[str, Any], query: str, intent: str = None) -> str:
    """
    Generates a human-readable explanation for why this item was chosen.
    """
    name = item.get("name", "").lower()
    desc = item.get("description", "").lower()
    signals = item.get("eco_signals", [])
    
    # 1. Check for Direct Match
    q_terms = query.lower().split()
    is_direct_match = any(term in name for term in q_terms if len(term) > 3)
    
    reason = "Similar product."
    if is_direct_match:
        reason = "Direct match for your search."
    elif intent and intent == item.get("category"):
        reason = f"Great {intent} option."
        
    # 2. Add Eco Reason
    if signals:
        top_signal = signals[0]
        reason += f" Better because: {top_signal}."
    elif item.get("eco_score", 5) > 7:
        reason += " High eco-rating."
        
    return reason

def check_category_match(text: str, category: str) -> bool:
    """
    Checks if the text contains any keywords for the given category.
    """
    category_map = {
        "Cleaning": ["soap", "detergent", "clean", "scrub", "dish", "wash", "laundry", "tablet", "concentrate"],
        "Personal Care": ["tooth", "brush", "shampoo", "body", "deodorant", "hair", "skin", "care", "paste", "floss"],
        "Apparel": ["shirt", "sock", "jean", "pant", "wear", "cloth", "fabric", "shoe", "sneaker", "cotton", "wool"],
        "Kitchen": ["bottle", "cup", "mug", "storage", "container", "utensil", "fork", "spoon", "straw"],
        "Electronics": ["phone", "case", "charger", "battery", "power", "cable"],
        "Coffee": ["coffee", "espresso", "latte", "bean", "roast", "brew", "mount", "cafe", "caffeine", "java", "coffeee"],
        "Beverage": ["water", "juice", "soda", "drink", "tea", "kombucha", "bottle", "liquid"],
        "Snack": ["cookie", "bar", "chip", "nack", "chocolate", "candy", "sweet", "oreo", "biscuit", "cracker"],
        "Food": ["pasta", "sauce", "oil", "rice", "grain", "meal", "food", "eat", "organic"]
    }
    
    keywords = category_map.get(category, [])
    text_lower = text.lower()
    return any(k in text_lower for k in keywords)

def apply_category_boost(results: List[Dict[str, Any]], category: str) -> List[Dict[str, Any]]:
    """
    Boosts score of items matching the detected category.
    """
    if not category:
        return results
        
    for item in results:
        item_cat = item.get("category", "")
        
        # Boost match
        if item_cat == category:
            # Boost final score by 15%
            item["_final_score"] = item.get("_final_score", 0) * 1.15
            item["match_reason"] = f"Category Match ({category}) + {item['match_reason']}"
        else:
            # Slight penalty for mismatch if intent was clear
            item["_final_score"] = item.get("_final_score", 0) * 0.9
            
    return results
