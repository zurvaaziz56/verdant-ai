# Verdant AI: The Sustainability Intelligence Engine 🌿✨

> **Built for SF Hacks 2026** | **Targeting: Best Use of Actian Vector & Best Hybrid Cloud Integration**

**Verdant AI** is a next-generation sustainability intelligence engine that doesn't just search for products—it actively finds **better automated alternatives**. By combining **Actian Vector** (high-performance vector search) with a real-time **Sustainability Swap Engine**, Verdant empowers users to make planet-positive choices instantly.

---

## 🚀 The Problem
Modern search engines are optimized for **relevance**, not **impact**.
*   Search for "Nutella" → Get Nutella (High Sugar, Palm Oil).
*   Search for "Coke" → Get Coke (High Fructose Corn Syrup, Plastic).
*   **Result:** Sustainability is a research project, not a default choice.

## 💡 The Solution: Verdant AI
We built an **Anchor-Based Swap Engine** that:
1.  **Understands Intent**: Identifies the "Anchor Product" you are searching for (e.g., Nutella).
2.  **Calculates Impact**: Real-time scoring of Carbon, Water, and Ingredient Purity using **OpenFoodFacts** data.
3.  **Forces a Swap**: Aggressively re-ranks results to prioritize **Palm Oil Free**, **Organic**, and **Ethical** alternatives.

---

## ⚙️ How It Works (The "Swap Engine" Pipeline)

### 1. Vector Search (Actian Vector) 🧠
*   We use **Actian Vector** running locally to store 384-dimensional embeddings of thousands of products.
*   **Millisecond Latency**: Vector search finds the semantic "neighborhood" of a query instantly.

### 2. The Anchor Logic ⚓️
*   Instead of just returning similar items, Verdant identifies the **Anchor** (the unhealthy/unsustainable product the user meant).
*   It creates a **Category Lock** to ensure we only compare apples to apples (e.g., "Hazelnut Spreads").

### 3. Sustainability Delta Scoring 📉
*   We calculate a dynamic **Improvement Score**:
    *   `Score = Candidate_Eco - Anchor_Eco`.
*   **Penalties**: Palm Oil (-40%), Plastic Packaging (-30%), High Sugar (-15%).
*   **Bonuses**: Organic (+25%), Fair Trade (+25%), Plastic Free (+35%).

### 4. Hybrid Cloud Ingestion (IBM webMethods) ☁️
*   A cloud workflow in **IBM webMethods** continuously crawls **OpenFoodFacts**, cleans the data, and pushes it to our local Vector instance.
*   This keeps our sustainability data fresh and verified.

---

## 🏆 Key Features for Demo
1.  **The "Nutella" Test**: Search for Nutella -> Verdant automatically swaps it for **Palm Oil Free / Organic** hazelnut spreads.
2.  **The "Coke" Pivot**: Search for Coke -> Verdant nudges you toward **Organic Cola** or **Kombucha** (Glass bottles, no corn syrup).
3.  **Plastic Radar**: The engine flags "Plastic Packaging" and prioritizes **Shampoo Bars** or **Refillable** options.
4.  **Real-Time Explanations**: Every result comes with a **"Why Better?"** tag (e.g., *"25 pts higher impact score"*).

---

## 🛠️ How to Run
### Prerequisites
*   Docker Desktop
*   Python 3.10+
*   Node.js 18+

### 1. Start the Backend (Brain)
```bash
cd backend
# Create virtual env & install dependencies
pip install -r requirements.txt
# Run the server
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### 2. Start the Frontend (Face)
```bash
cd frontend
npm install
npm run dev
```
*Open [http://localhost:3000](http://localhost:3000)*

### 3. Seed the Database
*   Open the **Dev Console** (Top Right Icon).
*   Click **"Load Seed Dataset"**.
*   Watch **Actian Vector** ingest 1000+ products in seconds.

---

## 📦 Tech Stack
*   **Vector Database**: Actian Vector (Dockerized)
*   **Backend**: Python, FastAPI, Sentence-Transformers (All-MiniLM-L6-v2)
*   **Frontend**: Next.js 14, React, Tailwind CSS, Framer Motion
*   **Data Pipeline**: IBM webMethods IWHI + OpenFoodFacts API

---
*Built with 💚 for SF Hacks 2026*
