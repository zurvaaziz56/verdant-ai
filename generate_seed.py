import json
import random

def generate_products():
    categories = {
        "Cleaning": [
            ("Dish Soap", [
                ("UltraClean Dish Liquid", "Standard dish soap in plastic bottle. Cuts grease effectively.", "Conventional Brand", 3.2, ["Plastic packaging", "Phosphates"]),
                ("DishMatix Ultra", "Heavy duty dishwashing liquid with lemon scent.", "HomePro", 2.8, ["Plastic bottle", "Synthetic fragrance"]),
                ("EcoSud Refillable Dish Soap", "Plant-based dish soap in aluminum refillable bottle.", "GreenClean", 8.5, ["Refillable", "Plant-based", "Plastic-free"]),
                ("DishBlock Solid Soap", "Solid dish soap block. Zero waste and plastic free.", "EarthScrub", 9.8, ["Zero waste", "Plastic-free", "Concentrated"]),
                ("Dissolve-It Dish Tablets", "Concentrated dish soap tablets. Just add water.", "PureTablet", 9.5, ["Waterless", "Compostable packaging", "Reduced carbon footprint"]),
                ("NatureWash Liquid", "Biodegradable dish soap in recycled plastic.", "NatureWash", 6.5, ["Recycled plastic", "Biodegradable"]),
             ]),
            ("Laundry Detergent", [
                ("BrightWhite Liquid Detergent", "Standard liquid detergent for bright whites.", "CleanCo", 3.0, ["Plastic jug", "Optical brighteners"]),
                ("StainBlaster Pods", "Single-use liquid detergent pods.", "QuickWash", 2.5, ["Microplastics", "Plastic box"]),
                ("EcoStrips Laundry Sheets", "Dehydrated laundry detergent strips in cardboard box.", "TruEarth", 9.6, ["Plastic-free", "Lightweight", "Biodegradable"]),
                ("Soap Nuts Natural", "Organic soap nuts for natural laundry washing.", "RawNature", 9.9, ["100% Natural", "Compostable", "Raw material"]),
                ("GentleCycle Plant Liquid", "Plant-based liquid detergent in sugar cane bottle.", "BotanicalWash", 7.8, ["Bioplastic", "Plant-based"]),
            ]),
            ("Surface Cleaner", [
                ("ChemGuard Multi-Surface", "Powerful chemical cleaner for all surfaces.", "IndustrialHome", 2.0, ["Harsh chemicals", "Toxic fumes"]),
                ("BleachSpray Max", "Chlorine bleach spray for disinfection.", "Cloromax", 1.8, ["Chlorine", "Toxic"]),
                ("CitrusEnzyme Cleaner", "Enzyme-based cleaner using citrus peels.", "BioScrub", 8.8, ["Non-toxic", "Biodegradable"]),
                ("Vinegar Concentrate", "Concentrated cleaning vinegar in glass bottle.", "OldSchool", 9.2, ["Glass bottle", "Non-toxic", "Refillable"]),
            ])
        ],
        "Personal Care": [
            ("Toothbrush", [
                ("Plastic Grip Toothbrush", "Standard plastic toothbrush with nylon bristles.", "DentX", 1.5, ["Non-recyclable plastic"]),
                ("Electric Brush Head Refill", "Replacement heads for electric toothbrush.", "TechDent", 2.0, ["Mixed materials", "Electronic waste"]),
                ("Bamboo Toothbrush", "Biodegradable bamboo handle with charcoal bristles.", "PandaSmile", 9.5, ["Biodegradable", "Plastic-free handle"]),
                ("Recycled Plastic Toothbrush", "Handle made from 100% recycled yogurt cups.", "Preserve", 7.5, ["Recycled materials", "Circular economy"]),
                ("Miswak Stick", "Natural teeth cleaning twig.", "Tradition", 10.0, ["100% Natural", "Zero processing"]),
            ]),
            ("Shampoo", [
                ("SilkySmooth Shampoo", "Daily shampoo for shiny hair in plastic bottle.", "SalonCare", 3.5, ["Sulfates", "Plastic packaging"]),
                ("AntiDandruff Clinical", "Strong chemical shampoo for flakes.", "MediScalp", 2.8, ["Chemical additives", "Medicinal"]),
                ("Shampoo Bar Argan", "Solid shampoo bar with argan oil. No plastic.", "Ethique", 9.7, ["Waterless", "Plastic-free", "Concentrated"]),
                ("Refillable Aluminum Shampoo", "Salon quality shampoo in returnable aluminum bottle.", "PlaineProducts", 9.0, ["Circular model", "Refillable", "Zero waste"]),
            ]),
            ("Body Wash", [
                ("OceanFresh Gel", "Blue gel body wash with microbeads.", "AquaScrub", 1.2, ["Microplastics", "Synthetic"]),
                ("CreamyMoisture Wash", "Moisturizing body wash in bulky plastic pump.", "SoftSkin", 3.0, ["Excess packaging", "Palm oil derivative"]),
                ("Castile Soap Bar", "Pure olive oil soap bar in paper wrap.", "DrPure", 9.8, ["Biodegradable", "Minimal packaging", "Natural"]),
                ("Powder-to-Gel Body Wash", "Powder concentrate you mix with water at home.", "Blueland", 9.4, ["Reduced shipping weight", "Refillable"]),
            ]),
            ("Deodorant", [
                ("SportSpray Aerosol", "Aerosol antiperspirant spray.", "ActiveDry", 1.8, ["VOCs", "Aerosol"]),
                ("Gel Stick Plastic", "Clear gel deodorant in plastic twist container.", "FreshGuard", 3.2, ["Plastic waste"]),
                ("Paper Tube Deodorant", "Natural deodorant in compostable push-up tube.", "NativeEarth", 9.3, ["Plastic-free", "Compostable", "Aluminum-free"]),
                ("Refillable Steel Deodorant", "Stainless steel case with bamboo refills.", "Wild", 8.9, ["Refillable", "Durable"]),
            ])
        ],
        "Apparel": [
            ("T-Shirt", [
                ("FastFashion Cotton Tee", "Standard cotton t-shirt, mass produced.", "TrendFast", 4.0, ["Water intensive", "Conventional cotton"]),
                ("PolyBlend V-Neck", "Cotton-polyester blend t-shirt.", "DailyWear", 3.5, ["Microplastic shedding", "Hard to recycle"]),
                ("Organic Cotton Classic", "GOTS certified organic cotton t-shirt.", "OrganicBasics", 9.1, ["Organic", "Fair trade", "Water saving"]),
                ("Hemp Blend Tee", "Durable t-shirt made from hemp and organic cotton.", "HempWear", 9.4, ["Durable", "Sustainable crop", "Antibacterial"]),
                ("Recycled Cotton Tee", "Made from post-consumer recycled cotton waste.", "ReThread", 9.6, ["Circular fashion", "Waste reduction"]),
            ]),
            ("Jeans", [
                ("Classic Blue Jeans", "Standard denim jeans, acid washed.", "DenimCo", 3.8, ["Chemical dyes", "Water intensive"]),
                ("Stretch Skinny Jeans", "Denim with high elastane content.", "FlexFit", 3.2, ["Mixed fibers", "Microplastics"]),
                ("Raw Denim Organic", "Unwashed organic cotton denim.", "Nudie", 8.8, ["Organic", "Durable", "Repairable"]),
                ("Upcycled Patchwork Jeans", "Jeans made from discarded denim scraps.", "ReDone", 9.5, ["Upcycled", "Unique"]),
            ]),
            ("Socks", [
                ("Value Pack Socks", "Synthetic blend athletic socks.", "SportBasics", 2.5, ["Synthetic", "Short lifespan"]),
                ("Bamboo Viscose Socks", "Soft socks made from bamboo rayon.", "ComfortStep", 6.5, ["Chemical processing", "Renewable source"]),
                ("Merino Wool Hiker", "Ethically sourced merino wool socks.", "SmartWool", 8.5, ["Natural fiber", "Durable", "Biodegradable"]),
            ])
        ],
        "Kitchen": [
            ("Water Bottle", [
                ("Disposable Water Bottle (24pk)", "Single-use plastic water bottles.", "PureSprings", 0.5, ["Single-use", "Plastic pollution"]),
                ("Cheap Plastic Reusable", "Hard plastic reusable bottle, may contain BPA.", "SportMate", 4.5, ["Plastic", "Potential leaching"]),
                ("Stainless Steel Insulated", "Double-wall vacuum insulated steel bottle.", "HydroFlask", 8.8, ["Durable", "Recyclable metal", "Plastic-free"]),
                ("Glass & Silicone Bottle", "Borosilicate glass bottle with silicone sleeve.", "Bkr", 8.2, ["Inert material", "Clean taste"]),
                ("Self-Cleaning UV Bottle", "Bottle with UV-C cap to purify water.", "Larq", 7.5, ["Electronic waste", "Long lasting"]),
            ]),
            ("Food Storage", [
                ("Plastic Ziploc Bags", "Disposable plastic sandwich bags.", "ZipSeal", 1.0, ["Single-use", "Landfill waste"]),
                ("Plastic Tupperware Set", "Polypropylene food containers.", "StoreIt", 5.0, ["Durable plastic", "Stains easily"]),
                ("Beeswax Wraps", "Cotton cloth infused with beeswax. Plastic wrap alternative.", "BeeCover", 9.4, ["Compostable", "Reusable", "Natural"]),
                ("Glass Snap Containers", "Tempered glass containers with bamboo lids.", "GlassLock", 9.0, ["Plastic-free", "Durable", "Oven safe"]),
                ("Silicone Stasher Bag", "Platinum silicone reusable storage bag.", "Stasher", 8.5, ["Reusable", "Heat resistant"]),
            ]),
            ("Utensils", [
                ("Plastic Cutlery Pack", "Disposable plastic forks and spoons.", "PartyTime", 0.8, ["Single-use", "Fragile"]),
                ("Bamboo Travel Set", "Reusable bamboo cutlery in a travel pouch.", "ToGoWare", 9.2, ["Sustainable", "Lightweight"]),
                ("Edible Spoons", "Cutlery made from baked grains.", "Bakeys", 9.6, ["Zero waste", "Edible"]),
            ])
        ],
        "Electronics": [
            ("Phone Case", [
                ("Silicone Gel Case", "Cheap flexible phone case.", "PhoneGuard", 2.5, ["Non-recyclable"]),
                ("Hard Plastic Shell", "Rigid polycarbonate case.", "SnapOn", 2.0, ["Petroleum based"]),
                ("Pela Compostable Case", "Phone case made from flax straw bioplastic.", "Pela", 9.5, ["Compostable", "Plant-based", "Protective"]),
                ("Recycled Ocean Plastic Case", "Case made from abandoned fishing nets.", "OceanWorks", 8.8, ["Recycled", "Ocean cleanup"]),
            ]),
            ("Batteries", [
                ("Alkaline AA Pack", "Single-use alkaline batteries.", "PowerMax", 1.5, ["Hazardous waste", "Single-use"]),
                ("Rechargeable NiMH", "Pre-charged rechargeable batteries.", "Eneloop", 8.5, ["Reusable 1000x", "Reduces waste"]),
                ("USB Rechargeable Batteries", "Batteries with built-in USB port for charging.", "PaleBlue", 8.0, ["Convenient", "Lithium"]),
            ])
        ]
    }

    products = []
    
    # Generate variations to reach ~100+ items
    # We have predefined ~45 base items.
    # We will expand them by adding slight variations in Scent/Color/Pack Size to create distinct SKUs.
    
    variations = {
        "Scent": ["Lavender", "Unscented", "Lemon", "Eucalyptus", "Fresh Rain", "Citrus"],
        "Size": ["Family Pack", "Travel Size", "Bulk Refill", "Starter Kit"],
        "Color": ["Blue", "Green", "White", "Black", "Natural"],
    }

    count = 1
    
    for category, subcats in categories.items():
        for subcat_name, items in subcats:
            for item in items:
                base_name, desc, brand, base_score, signals = item
                
                # Add the base item
                products.append({
                    "id": count,
                    "name": base_name,
                    "brand": brand,
                    "category": category,
                    "subcategory": subcat_name,
                    "description": desc,
                    "eco_score": base_score,
                    "eco_signals": signals
                })
                count += 1
                
                # Generate 1-2 variations for some items to pad the dataset
                # More variations for high-demand items or low-score to show clutter
                num_vars = 1 if base_score < 5 else 2
                
                for _ in range(num_vars):
                    if "Soap" in base_name or "Detergent" in base_name or "Wash" in base_name:
                        var = random.choice(variations["Scent"])
                        new_name = f"{base_name} ({var})"
                        products.append({
                            "id": count,
                            "name": new_name,
                            "brand": brand,
                            "category": category,
                            "subcategory": subcat_name,
                            "description": f"{desc} Now in {var} scent.",
                            "eco_score": base_score,
                            "eco_signals": signals
                        })
                        count += 1
                    elif "T-Shirt" in base_name or "Bottle" in base_name or "Case" in base_name:
                        var = random.choice(variations["Color"])
                        new_name = f"{base_name} - {var}"
                        products.append({
                            "id": count,
                            "name": new_name,
                            "brand": brand,
                            "category": category,
                            "subcategory": subcat_name,
                            "description": f"{desc} Color: {var}.",
                            "eco_score": base_score,
                            "eco_signals": signals
                        })
                        count += 1

    return products

if __name__ == "__main__":
    data = generate_products()
    with open("backend/seed_data.json", "w") as f:
        json.dump(data, f, indent=2)
    print(f"Generated {len(data)} products in backend/seed_data.json")
