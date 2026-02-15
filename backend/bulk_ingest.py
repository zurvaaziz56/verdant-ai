import requests
import json
import time

# Configuration
BACKEND_URL = "http://localhost:8000/upsert"
OFF_SEARCH_URL = "https://world.openfoodfacts.org/cgi/search.pl"

# 20+ diverse categories to ensure broad search coverage
CATEGORIES = [
    "Snacks", "Beverages", "Chocolate", "Chips", "Cereal", "Pasta", 
    "Vegan", "Gluten-free", "Organic", "Fair trade",
    "Household", "Cleaning", "Detergent", "Soap", "Shampoo", 
    "Toothpaste", "Deodorant", "Toilet paper", "Tissue", "Napkin",
    "Bamboo", "Recycled", "Plastic-free", "Sustainable"
]

PAGE_SIZE = 50

def fetch_category(category):
    print(f"Fetching '{category}' from OpenFoodFacts...")
    params = {
        "search_terms": category,
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page_size": PAGE_SIZE,
        "fields": "code,product_name,generic_name,brands,categories,categories_tags,ingredients_text,labels_tags,packaging_tags,image_url"
    }
    
    try:
        response = requests.get(OFF_SEARCH_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        items = data.get("products", [])
        print(f"  -> Found {len(items)} items.")
        return items
    except Exception as e:
        print(f"  -> Error fetching '{category}': {e}")
        return []

def push_to_backend(items):
    if not items:
        return
    
    payload = {"items": items}
    try:
        response = requests.post(BACKEND_URL, json=payload, timeout=30) # longer timeout for embeddings
        if response.status_code == 200:
            res_json = response.json()
            print(f"  -> Successfully ingested {res_json.get('inserted')} items into Actian.")
        else:
            print(f"  -> Backend Error {response.status_code}: {response.text}")
    except Exception as e:
        print(f"  -> Failed to push to backend: {e}")

def main():
    print("=== Bulk Ingestion Tool for EcoLens Local ===")
    print(f"Targeting {len(CATEGORIES)} categories to populate Actian VectorAI.\n")
    
    total_ingested = 0
    
    for cat in CATEGORIES:
        items = fetch_category(cat)
        if items:
            push_to_backend(items)
            total_ingested += len(items)
            # Be nice to APIs
            time.sleep(1) 
            
    print(f"\n=== Completed! Ingested approx {total_ingested} new products. ===")
    print("Your local database is now populated with real-world data.")
    print("Try searching for 'Oreo', 'Coke', or 'Bamboo' on the frontend!")

if __name__ == "__main__":
    main()
