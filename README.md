# 🍔 FoodieBot - AI Food Recommendation System

FoodieBot is an AI-powered conversational assistant for a fast food restaurant.  
It helps users discover menu items based on **preferences, mood, dietary needs, and budget** while tracking engagement with an **interest score**.  
Built with **Streamlit, SQLite, and Groq LLM API**, FoodieBot combines conversational AI, product search, and analytics in one app.

---

## ✨ Features

### 🗂️ Product Database
- SQLite-backed product catalog with fields:
  - `product_id`, `name`, `category`, `description`
  - `ingredients`, `price`, `calories`, `prep_time`
  - `dietary_tags`, `mood_tags`, `allergens`
  - `popularity_score`, `chef_special`, `limited_time`, `spice_level`
- Example entries:
  - **Grilled Chicken Salad** – Healthy salad with grilled chicken breast (350 cal, $11.99)
  - **Asian Sesame Salad** – Fresh greens with sesame dressing and almonds (290 cal, $10.49)

### 💬 Conversational AI
- FoodieBot engages users in natural conversation.
- Adjusts enthusiasm level based on **interest score** (0–100).
- Dynamically recommends items:
  - Example: *“Try our Grilled Chicken Salad ($11.99) – a guilt-free and satisfying choice!”*

### 📊 Interest Score
- Starts at **50%** baseline.
- Adjusted by engagement factors:
  - Positive: preferences, mood mentions, enthusiasm, order intent.
  - Negative: hesitation, rejection, budget concerns.
- Used to guide **recommendation tone** and **analytics**.

### 🔍 Smart Product Search
- Query products by:
  - Category (e.g., Burgers, Salads)
  - Price filters (`under $10`)
  - Dietary tags (`vegan`, `healthy`, `spicy`)
  - Mood tags (`comfort`, `fresh`)
- Orders results by **popularity score**.

### 📈 Analytics Dashboard
- Displays real-time **interest score** with progress bar.
- Shows **top product recommendations** by popularity.
- Tracks:
  - Total products
  - Conversation count
  - Category breakdown
- Supports session-based tracking via `session_id`.

---

## 🚀 Getting Started

### 1️⃣ Prerequisites
- Python 3.9+
- [Streamlit](https://streamlit.io/)
- [Groq Python SDK](https://github.com/groq/groq-python)
- SQLite (built-in with Python)

### 2️⃣ Installation
Clone this repo and install dependencies:
```bash
git clone https://github.com/yourusername/foodiebot.git
cd foodiebot
pip install -r requirements.txt
