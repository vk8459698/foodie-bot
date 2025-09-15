import streamlit as st
import sqlite3
import json
import re
import time
from datetime import datetime
from groq import Groq
import pandas as pd
import os

# Initialize Groq client
@st.cache_resource
def init_groq_client():
    api_key = os.getenv("GROQ_API_KEY", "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")
    return Groq(api_key=api_key)

client = init_groq_client()

# Database setup with better error handling
@st.cache_resource
def init_database():
    try:
        conn = sqlite3.connect('foodiebot.db', check_same_thread=False)
        cursor = conn.cursor()
        
        # Create products table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                product_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                ingredients TEXT,
                price REAL,
                calories INTEGER,
                prep_time TEXT,
                dietary_tags TEXT,
                mood_tags TEXT,
                allergens TEXT,
                popularity_score INTEGER,
                chef_special BOOLEAN,
                limited_time BOOLEAN,
                spice_level INTEGER,
                image_prompt TEXT
            )
        ''')
        
        # Create conversations table with correct column names
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_message TEXT,
                bot_response TEXT,
                interest_score REAL,
                timestamp DATETIME,
                session_id TEXT
            )
        ''')
        
        # Create analytics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT,
                data TEXT,
                timestamp DATETIME
            )
        ''')
        
        conn.commit()
        return conn
    except Exception as e:
        st.error(f"Database initialization error: {str(e)}")
        return None

def populate_sample_data(conn):
    if conn is None:
        return
        
    cursor = conn.cursor()
    
    try:
        # Check if data already exists
        cursor.execute("SELECT COUNT(*) FROM products")
        count = cursor.fetchone()[0]
        if count > 0:
            return
        
        # Expanded product database with 100 items
        products = [
            # Burgers (20 items)
            ("FF001", "Spicy Fusion Dragon Burger", "Burgers", "Korean gochujang meets American beef with kimchi slaw and sriracha aioli", '["beef patty", "gochujang sauce", "kimchi", "brioche bun", "sriracha aioli"]', 12.99, 680, "8-10 mins", '["spicy", "fusion", "contains_gluten"]', '["adventurous", "comfort", "indulgent"]', '["gluten", "soy", "dairy"]', 85, True, False, 7, "korean-fusion burger with kimchi and gochujang sauce on brioche bun"),
            ("FF002", "Classic Beef Deluxe", "Burgers", "Traditional beef burger with lettuce, tomato, cheese, and special sauce", '["beef patty", "lettuce", "tomato", "cheese", "special sauce", "sesame bun"]', 9.99, 540, "6-8 mins", '["classic", "contains_gluten"]', '["comfort", "satisfying"]', '["gluten", "dairy"]', 92, False, False, 2, "classic beef burger with fresh vegetables"),
            ("FF003", "Veggie Garden Burger", "Burgers", "Plant-based patty with avocado, sprouts, and herb mayo", '["plant patty", "avocado", "sprouts", "herb mayo", "whole grain bun"]', 11.49, 420, "7-9 mins", '["vegetarian", "healthy", "contains_gluten"]', '["fresh", "guilt-free"]', '["gluten"]', 78, False, False, 1, "colorful vegetarian burger with fresh greens"),
            ("FF004", "BBQ Bacon Bliss", "Burgers", "Smoky BBQ sauce with crispy bacon and onion rings", '["beef patty", "BBQ sauce", "bacon", "onion rings", "brioche bun"]', 13.49, 720, "9-11 mins", '["smoky", "indulgent", "contains_gluten"]', '["comfort", "indulgent"]', '["gluten", "pork"]', 88, True, False, 3, "BBQ burger loaded with bacon and onion rings"),
            ("FF005", "Mushroom Swiss Delight", "Burgers", "Sautéed mushrooms and melted Swiss cheese", '["beef patty", "mushrooms", "swiss cheese", "garlic aioli", "brioche bun"]', 11.99, 580, "8-10 mins", '["savory", "contains_gluten"]', '["comfort", "satisfying"]', '["gluten", "dairy"]', 81, False, False, 2, "gourmet burger with mushrooms and swiss"),
            ("FF006", "Jalapeño Popper Burger", "Burgers", "Spicy jalapeños, cream cheese, and crispy bacon", '["beef patty", "jalapeños", "cream cheese", "bacon", "brioche bun"]', 13.99, 650, "8-10 mins", '["spicy", "indulgent", "contains_gluten"]', '["bold", "indulgent"]', '["gluten", "dairy", "pork"]', 83, True, False, 6, "spicy jalapeño popper burger"),
            ("FF007", "Truffle Mushroom Burger", "Burgers", "Premium truffle aioli with wild mushrooms", '["beef patty", "truffle aioli", "wild mushrooms", "arugula", "brioche bun"]', 16.99, 620, "10-12 mins", '["gourmet", "savory", "contains_gluten"]', '["luxurious", "satisfying"]', '["gluten", "dairy"]', 79, True, False, 2, "gourmet truffle mushroom burger"),
            ("FF008", "Hawaiian Paradise Burger", "Burgers", "Grilled pineapple, ham, and teriyaki glaze", '["beef patty", "grilled pineapple", "ham", "teriyaki sauce", "brioche bun"]', 12.49, 590, "8-10 mins", '["sweet", "tropical", "contains_gluten"]', '["tropical", "satisfying"]', '["gluten", "soy", "pork"]', 82, False, False, 3, "tropical hawaiian burger"),
            ("FF009", "Buffalo Ranch Burger", "Burgers", "Buffalo sauce with crispy chicken and ranch dressing", '["chicken patty", "buffalo sauce", "ranch dressing", "lettuce", "brioche bun"]', 11.99, 580, "8-10 mins", '["spicy", "chicken", "contains_gluten"]', '["bold", "satisfying"]', '["gluten", "dairy"]', 84, False, False, 5, "spicy buffalo chicken burger"),
            ("FF010", "Tex-Mex Fiesta Burger", "Burgers", "Pepper jack cheese, salsa, and guacamole", '["beef patty", "pepper jack", "salsa", "guacamole", "jalapeños", "brioche bun"]', 13.29, 640, "8-10 mins", '["spicy", "mexican", "contains_gluten"]', '["bold", "satisfying"]', '["gluten", "dairy"]', 86, False, False, 4, "tex-mex style burger"),
            ("FF011", "Double Stack Deluxe", "Burgers", "Two beef patties with special sauce and cheese", '["two beef patties", "special sauce", "cheese", "lettuce", "sesame bun"]', 15.99, 820, "10-12 mins", '["hearty", "classic", "contains_gluten"]', '["indulgent", "satisfying"]', '["gluten", "dairy"]', 89, True, False, 2, "double beef burger"),
            ("FF012", "Fish & Chips Burger", "Burgers", "Crispy fish fillet with tartar sauce", '["fish fillet", "tartar sauce", "lettuce", "tomato", "brioche bun"]', 12.49, 520, "8-10 mins", '["crispy", "seafood", "contains_gluten"]', '["fresh", "satisfying"]', '["gluten", "fish"]', 77, False, False, 1, "crispy fish burger"),
            ("FF013", "Turkey Club Burger", "Burgers", "Ground turkey with bacon and avocado", '["turkey patty", "bacon", "avocado", "lettuce", "tomato", "whole grain bun"]', 12.99, 510, "8-10 mins", '["healthy", "turkey", "contains_gluten"]', '["fresh", "satisfying"]', '["gluten", "pork"]', 80, False, False, 2, "turkey club burger"),
            ("FF014", "Lamb Mediterranean Burger", "Burgers", "Seasoned lamb with feta and tzatziki", '["lamb patty", "feta cheese", "tzatziki", "cucumber", "pita bun"]', 17.99, 630, "10-12 mins", '["gourmet", "mediterranean", "contains_gluten"]', '["exotic", "satisfying"]', '["gluten", "dairy"]', 76, True, False, 3, "mediterranean lamb burger"),
            ("FF015", "Portobello Mushroom Burger", "Burgers", "Grilled portobello cap with roasted peppers", '["portobello mushroom", "roasted peppers", "goat cheese", "arugula", "brioche bun"]', 13.49, 380, "8-10 mins", '["vegetarian", "gourmet", "contains_gluten"]', '["fresh", "guilt-free"]', '["gluten", "dairy"]', 74, False, False, 1, "grilled portobello burger"),
            ("FF016", "Chili Cheese Burger", "Burgers", "House chili with cheddar cheese", '["beef patty", "house chili", "cheddar cheese", "onions", "brioche bun"]', 14.49, 710, "10-12 mins", '["hearty", "spicy", "contains_gluten"]', '["comfort", "indulgent"]', '["gluten", "dairy"]', 87, False, False, 4, "chili cheese burger"),
            ("FF017", "Breakfast Burger", "Burgers", "Beef patty with fried egg and hash browns", '["beef patty", "fried egg", "hash browns", "bacon", "brioche bun"]', 13.99, 690, "10-12 mins", '["breakfast", "hearty", "contains_gluten"]', '["energizing", "indulgent"]', '["gluten", "dairy", "eggs", "pork"]', 85, False, False, 3, "breakfast burger with egg"),
            ("FF018", "Black Bean Quinoa Burger", "Burgers", "Plant-based black bean and quinoa patty", '["black bean patty", "quinoa", "avocado", "sprouts", "whole grain bun"]', 12.49, 450, "8-10 mins", '["vegan", "healthy", "contains_gluten"]', '["fresh", "guilt-free"]', '["gluten"]', 72, False, False, 1, "vegan black bean burger"),
            ("FF019", "Smokehouse BBQ Burger", "Burgers", "Pulled pork and beef patty combo", '["beef patty", "pulled pork", "BBQ sauce", "coleslaw", "brioche bun"]', 16.49, 780, "12-15 mins", '["smoky", "indulgent", "contains_gluten"]', '["indulgent", "satisfying"]', '["gluten", "pork"]', 90, True, False, 3, "smokehouse combo burger"),
            ("FF020", "Greek Style Burger", "Burgers", "Lamb and beef blend with Greek seasonings", '["lamb-beef patty", "feta", "olives", "tomato", "pita bun"]', 15.49, 600, "10-12 mins", '["mediterranean", "gourmet", "contains_gluten"]', '["exotic", "satisfying"]', '["gluten", "dairy"]', 78, False, False, 2, "greek style burger"),

            # Pizza (15 items)
            ("FF021", "Margherita Supreme", "Pizza", "Fresh basil, mozzarella, and San Marzano tomatoes", '["pizza dough", "mozzarella", "basil", "san marzano tomatoes"]', 14.99, 520, "12-15 mins", '["classic", "vegetarian", "contains_gluten"]', '["comfort", "traditional"]', '["gluten", "dairy"]', 89, False, False, 1, "classic margherita pizza with fresh basil"),
            ("FF022", "Meat Lovers Paradise", "Pizza", "Pepperoni, sausage, bacon, and ham on cheese pizza", '["pizza dough", "pepperoni", "sausage", "bacon", "ham", "mozzarella"]', 18.99, 780, "15-18 mins", '["meaty", "indulgent", "contains_gluten"]', '["indulgent", "satisfying"]', '["gluten", "dairy", "pork"]', 91, True, False, 2, "loaded meat lovers pizza"),
            ("FF023", "BBQ Chicken Ranch", "Pizza", "Grilled chicken, BBQ sauce, red onions, and ranch drizzle", '["pizza dough", "grilled chicken", "BBQ sauce", "red onions", "ranch", "mozzarella"]', 16.99, 640, "13-16 mins", '["smoky", "chicken", "contains_gluten"]', '["comfort", "satisfying"]', '["gluten", "dairy"]', 86, False, False, 2, "BBQ chicken pizza with ranch drizzle"),
            ("FF024", "Hawaiian Luau", "Pizza", "Ham, pineapple, and extra cheese", '["pizza dough", "ham", "pineapple", "mozzarella", "tomato sauce"]', 15.99, 590, "12-15 mins", '["sweet", "tropical", "contains_gluten"]', '["tropical", "comfort"]', '["gluten", "dairy", "pork"]', 82, False, False, 1, "hawaiian pizza"),
            ("FF025", "Veggie Garden Supreme", "Pizza", "Bell peppers, mushrooms, olives, and onions", '["pizza dough", "bell peppers", "mushrooms", "olives", "onions", "mozzarella"]', 16.49, 480, "12-15 mins", '["vegetarian", "healthy", "contains_gluten"]', '["fresh", "satisfying"]', '["gluten", "dairy"]', 79, False, False, 1, "veggie supreme pizza"),
            ("FF026", "Buffalo Chicken", "Pizza", "Spicy buffalo chicken with blue cheese drizzle", '["pizza dough", "buffalo chicken", "blue cheese", "celery", "mozzarella"]', 17.49, 650, "13-16 mins", '["spicy", "chicken", "contains_gluten"]', '["bold", "satisfying"]', '["gluten", "dairy"]', 84, False, False, 6, "buffalo chicken pizza"),
            ("FF027", "Mediterranean Delight", "Pizza", "Feta, olives, sun-dried tomatoes, and spinach", '["pizza dough", "feta", "olives", "sun-dried tomatoes", "spinach", "olive oil"]', 17.99, 510, "12-15 mins", '["mediterranean", "vegetarian", "contains_gluten"]', '["fresh", "exotic"]', '["gluten", "dairy"]', 77, False, False, 2, "mediterranean style pizza"),
            ("FF028", "Four Cheese Blend", "Pizza", "Mozzarella, cheddar, parmesan, and goat cheese", '["pizza dough", "mozzarella", "cheddar", "parmesan", "goat cheese"]', 16.99, 620, "12-15 mins", '["cheesy", "vegetarian", "contains_gluten"]', '["indulgent", "comfort"]', '["gluten", "dairy"]', 88, True, False, 1, "four cheese pizza"),
            ("FF029", "Spicy Italian", "Pizza", "Pepperoni, Italian sausage, jalapeños, and hot sauce", '["pizza dough", "pepperoni", "italian sausage", "jalapeños", "hot sauce", "mozzarella"]', 18.49, 700, "15-18 mins", '["spicy", "italian", "contains_gluten"]', '["bold", "satisfying"]', '["gluten", "dairy", "pork"]', 85, False, False, 7, "spicy italian pizza"),
            ("FF030", "White Sauce Chicken", "Pizza", "Garlic white sauce with grilled chicken and herbs", '["pizza dough", "white sauce", "grilled chicken", "herbs", "mozzarella"]', 17.99, 580, "13-16 mins", '["creamy", "chicken", "contains_gluten"]', '["comfort", "satisfying"]', '["gluten", "dairy"]', 83, False, False, 2, "white sauce chicken pizza"),
            ("FF031", "Taco Pizza", "Pizza", "Ground beef, salsa, lettuce, and cheese", '["pizza dough", "ground beef", "salsa", "lettuce", "cheddar", "sour cream"]', 17.49, 640, "15-18 mins", '["mexican", "fusion", "contains_gluten"]', '["bold", "satisfying"]', '["gluten", "dairy"]', 81, False, False, 3, "taco style pizza"),
            ("FF032", "Seafood Special", "Pizza", "Shrimp, crab, and garlic white sauce", '["pizza dough", "shrimp", "crab", "garlic sauce", "mozzarella"]', 22.99, 550, "15-18 mins", '["seafood", "gourmet", "contains_gluten"]', '["luxurious", "satisfying"]', '["gluten", "dairy", "seafood"]', 76, True, False, 2, "seafood pizza"),
            ("FF033", "Breakfast Pizza", "Pizza", "Scrambled eggs, bacon, and cheese", '["pizza dough", "scrambled eggs", "bacon", "cheddar", "hollandaise"]', 16.99, 620, "13-16 mins", '["breakfast", "hearty", "contains_gluten"]', '["energizing", "comfort"]', '["gluten", "dairy", "eggs", "pork"]', 80, False, False, 2, "breakfast pizza"),
            ("FF034", "Mushroom Truffle", "Pizza", "Wild mushrooms with truffle oil", '["pizza dough", "wild mushrooms", "truffle oil", "parmesan", "arugula"]', 20.99, 480, "12-15 mins", '["gourmet", "vegetarian", "contains_gluten"]', '["luxurious", "satisfying"]', '["gluten", "dairy"]', 75, True, False, 1, "truffle mushroom pizza"),
            ("FF035", "Pesto Chicken", "Pizza", "Basil pesto with grilled chicken and tomatoes", '["pizza dough", "basil pesto", "grilled chicken", "cherry tomatoes", "mozzarella"]', 17.99, 560, "13-16 mins", '["herby", "chicken", "contains_gluten"]', '["fresh", "satisfying"]', '["gluten", "dairy"]', 82, False, False, 2, "pesto chicken pizza"),

            # Fried Chicken (10 items)
            ("FF036", "Nashville Hot Wings", "Fried Chicken", "Crispy wings tossed in authentic Nashville hot sauce", '["chicken wings", "nashville hot sauce", "pickle chips"]', 13.99, 680, "12-15 mins", '["spicy", "crispy"]', '["bold", "satisfying"]', '["none"]', 87, True, False, 8, "crispy nashville hot wings"),
            ("FF037", "Honey Glazed Tenders", "Fried Chicken", "Golden chicken tenders with honey glaze", '["chicken tenders", "honey glaze", "sesame seeds"]', 11.99, 520, "10-12 mins", '["sweet", "crispy"]', '["comfort", "satisfying"]', '["none"]', 85, False, False, 2, "golden honey glazed chicken tenders"),
            ("FF038", "Buffalo Cauliflower Bites", "Fried Chicken", "Crispy cauliflower in buffalo sauce", '["cauliflower", "buffalo sauce", "ranch dip"]', 9.99, 380, "8-10 mins", '["spicy", "vegetarian", "crispy"]', '["bold", "guilt-free"]', '["none"]', 78, False, False, 5, "buffalo cauliflower bites"),
            ("FF039", "Korean Fried Chicken", "Fried Chicken", "Double-fried chicken with Korean glaze", '["chicken wings", "korean glaze", "scallions", "sesame seeds"]', 15.99, 720, "15-18 mins", '["sweet", "spicy", "fusion"]', '["adventurous", "satisfying"]', '["soy"]', 83, True, False, 6, "korean fried chicken"),
            ("FF040", "Popcorn Chicken", "Fried Chicken", "Bite-sized crispy chicken pieces", '["chicken pieces", "seasoned flour", "honey mustard"]', 8.99, 480, "8-10 mins", '["crispy", "classic"]', '["comfort", "satisfying"]', '["none"]', 89, False, False, 2, "popcorn chicken"),
            ("FF041", "BBQ Chicken Wings", "Fried Chicken", "Smoky BBQ glazed chicken wings", '["chicken wings", "BBQ glaze", "coleslaw"]', 12.99, 640, "12-15 mins", '["smoky", "sweet"]', '["comfort", "satisfying"]', '["none"]', 86, False, False, 3, "BBQ chicken wings"),
            ("FF042", "Lemon Pepper Wings", "Fried Chicken", "Crispy wings with lemon pepper seasoning", '["chicken wings", "lemon pepper", "celery sticks"]', 12.49, 580, "12-15 mins", '["zesty", "crispy"]', '["fresh", "satisfying"]', '["none"]', 82, False, False, 3, "lemon pepper wings"),
            ("FF043", "Chicken Strips Combo", "Fried Chicken", "Hand-breaded chicken strips with dipping sauces", '["chicken strips", "breading", "multiple sauces"]', 10.99, 550, "10-12 mins", '["crispy", "classic"]', '["comfort", "satisfying"]', '["none"]', 88, False, False, 2, "chicken strips"),
            ("FF044", "Spicy Jalapeño Poppers", "Fried Chicken", "Breaded jalapeños stuffed with cheese", '["jalapeños", "cream cheese", "breading"]', 7.99, 420, "8-10 mins", '["spicy", "cheesy", "crispy"]', '["bold", "indulgent"]', '["dairy"]', 84, False, False, 6, "jalapeño poppers"),
            ("FF045", "Teriyaki Chicken Bites", "Fried Chicken", "Crispy chicken with teriyaki glaze", '["chicken bites", "teriyaki sauce", "pineapple"]', 11.49, 500, "10-12 mins", '["sweet", "asian", "crispy"]', '["satisfying", "comfort"]', '["soy"]', 81, False, False, 3, "teriyaki chicken bites"),

            # Tacos & Wraps (15 items)
            ("FF046", "Fire Dragon Tacos", "Tacos & Wraps", "Korean chili beef with jalapeño lime crema", '["corn tortillas", "korean chili beef", "jalapeño lime crema", "cabbage slaw"]', 8.99, 420, "6-8 mins", '["spicy", "fusion"]', '["adventurous", "bold"]', '["dairy"]', 82, True, False, 7, "spicy korean fusion tacos"),
            ("FF047", "California Fish Wraps", "Tacos & Wraps", "Grilled fish with avocado and mango salsa", '["flour tortilla", "grilled fish", "avocado", "mango salsa", "lettuce"]', 12.49, 380, "8-10 mins", '["healthy", "fresh"]', '["fresh", "light"]', '["gluten", "fish"]', 76, False, False, 1, "fresh california fish wraps"),
            ("FF048", "Chicken Caesar Wrap", "Tacos & Wraps", "Grilled chicken with Caesar dressing and romaine", '["flour tortilla", "grilled chicken", "caesar dressing", "romaine", "parmesan"]', 10.99, 490, "6-8 mins", '["classic", "fresh"]', '["satisfying", "fresh"]', '["gluten", "dairy"]', 83, False, False, 2, "chicken caesar wrap"),
            ("FF049", "Carnitas Street Tacos", "Tacos & Wraps", "Slow-cooked pork with onions and cilantro", '["corn tortillas", "carnitas", "onions", "cilantro", "lime"]', 9.99, 450, "6-8 mins", '["authentic", "savory"]', '["traditional", "satisfying"]', '["pork"]', 87, False, False, 3, "carnitas street tacos"),
            ("FF050", "Veggie Hummus Wrap", "Tacos & Wraps", "Fresh vegetables with hummus spread", '["flour tortilla", "hummus", "cucumber", "tomatoes", "sprouts"]', 8.99, 320, "5-7 mins", '["vegetarian", "healthy"]', '["fresh", "guilt-free"]', '["gluten", "sesame"]', 74, False, False, 1, "veggie hummus wrap"),
            ("FF051", "Buffalo Chicken Wrap", "Tacos & Wraps", "Spicy buffalo chicken with ranch and lettuce", '["flour tortilla", "buffalo chicken", "ranch", "lettuce", "tomatoes"]', 11.49, 520, "6-8 mins", '["spicy", "classic"]', '["bold", "satisfying"]', '["gluten", "dairy"]', 85, False, False, 5, "buffalo chicken wrap"),
            ("FF052", "Steak Fajita Wrap", "Tacos & Wraps", "Seasoned steak with peppers and onions", '["flour tortilla", "fajita steak", "bell peppers", "onions", "cheese"]', 13.49, 580, "8-10 mins", '["hearty", "mexican"]', '["satisfying", "bold"]', '["gluten", "dairy"]', 86, False, False, 3, "steak fajita wrap"),
            ("FF053", "Asian Lettuce Wraps", "Tacos & Wraps", "Ground chicken with Asian seasonings in lettuce cups", '["lettuce cups", "ground chicken", "asian sauce", "water chestnuts"]', 10.99, 290, "6-8 mins", '["healthy", "asian", "low-carb"]', '["fresh", "light"]', '["soy"]', 78, False, False, 2, "asian lettuce wraps"),
            ("FF054", "Black Bean Quesadilla", "Tacos & Wraps", "Black beans and cheese in grilled tortilla", '["flour tortilla", "black beans", "cheese", "peppers", "sour cream"]', 9.49, 480, "6-8 mins", '["vegetarian", "cheesy"]', '["comfort", "satisfying"]', '["gluten", "dairy"]', 80, False, False, 2, "black bean quesadilla"),
            ("FF055", "Turkey Club Wrap", "Tacos & Wraps", "Turkey, bacon, and avocado wrap", '["flour tortilla", "turkey", "bacon", "avocado", "lettuce", "tomato"]', 11.99, 490, "6-8 mins", '["classic", "fresh"]', '["satisfying", "fresh"]', '["gluten", "pork"]', 82, False, False, 2, "turkey club wrap"),
            ("FF056", "Greek Gyro", "Tacos & Wraps", "Lamb and beef with tzatziki in pita", '["pita bread", "gyro meat", "tzatziki", "onions", "tomatoes"]', 12.99, 540, "8-10 mins", '["mediterranean", "authentic"]', '["exotic", "satisfying"]', '["gluten", "dairy"]', 79, False, False, 3, "greek gyro"),
            ("FF057", "Shrimp Avocado Wrap", "Tacos & Wraps", "Grilled shrimp with avocado and cilantro lime", '["flour tortilla", "grilled shrimp", "avocado", "cilantro lime", "lettuce"]', 13.99, 420, "8-10 mins", '["seafood", "fresh"]', '["light", "satisfying"]', '["gluten", "seafood"]', 77, False, False, 2, "shrimp avocado wrap"),
            ("FF058", "Breakfast Burrito", "Tacos & Wraps", "Scrambled eggs, bacon, cheese, and potatoes", '["flour tortilla", "scrambled eggs", "bacon", "cheese", "potatoes"]', 9.99, 650, "8-10 mins", '["breakfast", "hearty"]', '["energizing", "satisfying"]', '["gluten", "dairy", "eggs", "pork"]', 88, False, False, 2, "breakfast burrito"),
            ("FF059", "Veggie Fajita Wrap", "Tacos & Wraps", "Grilled vegetables with peppers and onions", '["flour tortilla", "grilled vegetables", "bell peppers", "onions", "guacamole"]', 10.49, 390, "6-8 mins", '["vegetarian", "healthy"]', '["fresh", "satisfying"]', '["gluten"]', 75, False, False, 2, "veggie fajita wrap"),
            ("FF060", "Pulled Pork Tacos", "Tacos & Wraps", "Slow-cooked pulled pork with BBQ sauce", '["corn tortillas", "pulled pork", "BBQ sauce", "coleslaw"]', 10.99, 520, "6-8 mins", '["smoky", "hearty"]', '["comfort", "satisfying"]', '["pork"]', 84, False, False, 3, "pulled pork tacos"),

            # Sides & Appetizers (15 items)
            ("FF061", "Loaded Bacon Fries", "Sides & Appetizers", "Crispy fries loaded with bacon, cheese, and green onions", '["french fries", "bacon", "cheese sauce", "green onions"]', 7.99, 580, "8-10 mins", '["indulgent", "loaded"]', '["indulgent", "comfort"]', '["dairy", "pork"]', 88, False, False, 2, "loaded fries with bacon and cheese"),
            ("FF062", "Onion Ring Tower", "Sides & Appetizers", "Golden crispy onion rings stacked high", '["onions", "beer batter", "panko breadcrumbs"]', 6.99, 450, "6-8 mins", '["crispy", "classic"]', '["comfort", "satisfying"]', '["gluten"]', 84, False, False, 1, "crispy golden onion rings"),
            ("FF063", "Mozzarella Sticks", "Sides & Appetizers", "Breaded mozzarella with marinara sauce", '["mozzarella", "breadcrumbs", "marinara sauce"]', 8.49, 520, "6-8 mins", '["cheesy", "crispy"]', '["comfort", "indulgent"]', '["gluten", "dairy"]', 89, False, False, 1, "mozzarella sticks"),
            ("FF064", "Sweet Potato Fries", "Sides & Appetizers", "Crispy sweet potato fries with honey dipping sauce", '["sweet potatoes", "honey sauce"]', 6.49, 380, "8-10 mins", '["sweet", "healthy"]', '["guilt-free", "satisfying"]', '["none"]', 82, False, False, 1, "sweet potato fries"),
            ("FF065", "Buffalo Chicken Dip", "Sides & Appetizers", "Creamy buffalo dip with tortilla chips", '["buffalo chicken", "cream cheese", "tortilla chips"]', 9.99, 640, "5-7 mins", '["spicy", "creamy"]', '["indulgent", "bold"]', '["dairy"]', 86, False, False, 4, "buffalo chicken dip"),
            ("FF066", "Loaded Nachos", "Sides & Appetizers", "Tortilla chips with cheese, jalapeños, and toppings", '["tortilla chips", "cheese sauce", "jalapeños", "sour cream", "guacamole"]', 11.99, 720, "8-10 mins", '["loaded", "mexican"]', '["indulgent", "satisfying"]', '["dairy"]', 87, False, False, 3, "loaded nachos"),
            ("FF067", "Chicken Quesadilla Bites", "Sides & Appetizers", "Mini quesadillas with chicken and cheese", '["flour tortillas", "chicken", "cheese", "peppers"]', 8.99, 480, "6-8 mins", '["cheesy", "bite-sized"]', '["comfort", "satisfying"]', '["gluten", "dairy"]', 85, False, False, 2, "chicken quesadilla bites"),
            ("FF068", "Fried Pickles", "Sides & Appetizers", "Battered and fried pickle spears", '["pickle spears", "batter", "ranch dip"]', 6.99, 320, "6-8 mins", '["tangy", "crispy"]', '["bold", "comfort"]', '["gluten"]', 78, False, False, 2, "fried pickles"),
            ("FF069", "Garlic Bread Sticks", "Sides & Appetizers", "Buttery garlic bread with marinara", '["bread", "garlic butter", "marinara sauce"]', 5.99, 420, "5-7 mins", '["garlic", "buttery"]', '["comfort", "satisfying"]', '["gluten", "dairy"]', 83, False, False, 1, "garlic bread sticks"),
            ("FF070", "Potato Skins", "Sides & Appetizers", "Loaded potato skins with bacon and cheese", '["potato skins", "bacon", "cheese", "sour cream", "chives"]', 9.49, 560, "10-12 mins", '["loaded", "hearty"]', '["indulgent", "comfort"]', '["dairy", "pork"]', 84, False, False, 2, "loaded potato skins"),
            ("FF071", "Spinach Artichoke Dip", "Sides & Appetizers", "Creamy dip with tortilla chips", '["spinach", "artichokes", "cream cheese", "tortilla chips"]', 10.49, 580, "5-7 mins", '["creamy", "vegetarian"]', '["indulgent", "comfort"]', '["dairy"]', 81, False, False, 1, "spinach artichoke dip"),
            ("FF072", "Coconut Shrimp", "Sides & Appetizers", "Breaded coconut shrimp with sweet chili sauce", '["shrimp", "coconut flakes", "sweet chili sauce"]', 12.99, 420, "8-10 mins", '["seafood", "sweet", "crispy"]', '["exotic", "satisfying"]', '["seafood"]', 79, False, False, 2, "coconut shrimp"),
            ("FF073", "Mac and Cheese Bites", "Sides & Appetizers", "Fried mac and cheese balls", '["mac and cheese", "breadcrumbs"]', 8.99, 520, "6-8 mins", '["cheesy", "comfort", "crispy"]', '["indulgent", "comfort"]', '["gluten", "dairy"]', 88, False, False, 1, "mac and cheese bites"),
            ("FF074", "Avocado Fries", "Sides & Appetizers", "Breaded avocado slices with chipotle mayo", '["avocado", "breadcrumbs", "chipotle mayo"]', 9.49, 380, "6-8 mins", '["healthy", "crispy"]', '["guilt-free", "satisfying"]', '["gluten"]', 76, False, False, 2, "avocado fries"),
            ("FF075", "Cauliflower Wings", "Sides & Appetizers", "Battered cauliflower with your choice of sauce", '["cauliflower", "batter", "buffalo sauce"]', 8.49, 340, "8-10 mins", '["vegetarian", "healthy", "crispy"]', '["guilt-free", "bold"]', '["gluten"]', 77, False, False, 3, "cauliflower wings"),

            # Beverages (10 items)
            ("FF076", "Chocolate Peanut Shake", "Beverages", "Rich chocolate shake with peanut butter swirl", '["ice cream", "milk", "chocolate syrup", "peanut butter"]', 5.99, 520, "3-5 mins", '["sweet", "rich"]', '["indulgent", "comfort"]', '["dairy", "nuts"]', 89, False, False, 0, "rich chocolate peanut butter shake"),
            ("FF077", "Tropical Mango Smoothie", "Beverages", "Fresh mango blended with coconut milk", '["mango", "coconut milk", "ice", "lime juice"]', 4.99, 280, "2-3 mins", '["tropical", "refreshing"]', '["refreshing", "healthy"]', '["none"]', 81, False, False, 0, "tropical mango coconut smoothie"),
            ("FF078", "Strawberry Banana Smoothie", "Beverages", "Fresh strawberries and banana with yogurt", '["strawberries", "banana", "yogurt", "honey"]', 4.49, 240, "2-3 mins", '["fruity", "healthy"]', '["refreshing", "energizing"]', '["dairy"]', 83, False, False, 0, "strawberry banana smoothie"),
            ("FF079", "Classic Vanilla Milkshake", "Beverages", "Creamy vanilla milkshake with whipped cream", '["vanilla ice cream", "milk", "whipped cream"]', 4.99, 450, "3-5 mins", '["classic", "creamy"]', '["comfort", "indulgent"]', '["dairy"]', 87, False, False, 0, "vanilla milkshake"),
            ("FF080", "Iced Coffee Float", "Beverages", "Cold brew coffee with vanilla ice cream", '["cold brew coffee", "vanilla ice cream"]', 5.49, 320, "2-3 mins", '["caffeinated", "sweet"]', '["energizing", "indulgent"]', '["dairy"]', 78, False, False, 0, "iced coffee float"),
            ("FF081", "Green Power Smoothie", "Beverages", "Spinach, apple, and banana health blend", '["spinach", "apple", "banana", "almond milk"]', 5.99, 180, "2-3 mins", '["healthy", "green"]', '["energizing", "guilt-free"]', '["nuts"]', 74, False, False, 0, "green power smoothie"),
            ("FF082", "Orange Creamsicle Shake", "Beverages", "Orange and vanilla ice cream blend", '["orange juice", "vanilla ice cream", "cream"]', 5.49, 380, "3-5 mins", '["citrus", "creamy"]', '["nostalgic", "refreshing"]', '["dairy"]', 82, False, False, 0, "orange creamsicle shake"),
            ("FF083", "Caramel Macchiato Frappe", "Beverages", "Iced coffee with caramel and whipped cream", '["espresso", "caramel", "milk", "whipped cream"]', 6.49, 420, "3-5 mins", '["caffeinated", "sweet"]', '["energizing", "indulgent"]', '["dairy"]', 85, False, False, 0, "caramel macchiato frappe"),
            ("FF084", "Berry Blast Smoothie", "Beverages", "Mixed berries with Greek yogurt", '["mixed berries", "greek yogurt", "honey"]', 5.49, 220, "2-3 mins", '["fruity", "healthy"]', '["refreshing", "energizing"]', '["dairy"]', 80, False, False, 0, "berry blast smoothie"),
            ("FF085", "Root Beer Float", "Beverages", "Classic root beer with vanilla ice cream", '["root beer", "vanilla ice cream"]', 4.49, 350, "2-3 mins", '["classic", "fizzy"]', '["nostalgic", "comfort"]', '["dairy"]', 86, False, False, 0, "root beer float"),

            # Desserts (10 items)
            ("FF086", "Warm Chocolate Chip Cookies", "Desserts", "Fresh baked chocolate chip cookies served warm", '["flour", "chocolate chips", "butter", "brown sugar"]', 3.99, 320, "2-3 mins", '["sweet", "warm"]', '["comfort", "nostalgic"]', '["gluten", "dairy"]', 92, False, False, 0, "warm chocolate chip cookies"),
            ("FF087", "Salted Caramel Ice Cream", "Desserts", "Creamy vanilla ice cream with salted caramel swirl", '["vanilla ice cream", "salted caramel", "sea salt"]', 4.49, 280, "1-2 mins", '["sweet", "creamy"]', '["indulgent", "comfort"]', '["dairy"]', 86, False, False, 0, "salted caramel ice cream"),
            ("FF088", "Apple Pie à la Mode", "Desserts", "Warm apple pie with vanilla ice cream", '["apple pie", "vanilla ice cream", "cinnamon"]', 6.99, 450, "3-5 mins", '["warm", "fruity"]', '["comfort", "nostalgic"]', '["gluten", "dairy"]', 88, False, False, 0, "apple pie with ice cream"),
            ("FF089", "Chocolate Lava Cake", "Desserts", "Warm chocolate cake with molten center", '["chocolate cake", "chocolate ganache", "powdered sugar"]', 7.49, 520, "5-7 mins", '["rich", "warm"]', '["indulgent", "luxurious"]', '["gluten", "dairy", "eggs"]', 84, True, False, 0, "chocolate lava cake"),
            ("FF090", "Cheesecake Slice", "Desserts", "New York style cheesecake with berry topping", '["cream cheese", "graham crust", "berry sauce"]', 5.99, 380, "2-3 mins", '["creamy", "rich"]', '["indulgent", "satisfying"]', '["gluten", "dairy", "eggs"]', 87, False, False, 0, "new york cheesecake"),
            ("FF091", "Tiramisu Cup", "Desserts", "Individual tiramisu with coffee and mascarpone", '["ladyfingers", "espresso", "mascarpone", "cocoa"]', 6.49, 340, "2-3 mins", '["coffee", "creamy"]', '["luxurious", "satisfying"]', '["gluten", "dairy", "eggs"]', 81, False, False, 0, "tiramisu cup"),
            ("FF092", "Brownie Sundae", "Desserts", "Warm fudge brownie with ice cream and toppings", '["fudge brownie", "vanilla ice cream", "hot fudge", "whipped cream"]', 7.99, 580, "3-5 mins", '["rich", "warm"]', '["indulgent", "comfort"]', '["gluten", "dairy", "eggs"]', 90, False, False, 0, "brownie sundae"),
            ("FF093", "Fruit Tart", "Desserts", "Fresh fruit tart with pastry cream", '["pastry shell", "pastry cream", "fresh fruit"]', 5.49, 290, "2-3 mins", '["fruity", "fresh"]', '["light", "satisfying"]', '["gluten", "dairy", "eggs"]', 79, False, False, 0, "fresh fruit tart"),
            ("FF094", "Banana Split", "Desserts", "Classic banana split with three scoops", '["banana", "three ice cream scoops", "toppings", "whipped cream"]', 8.99, 650, "3-5 mins", '["fruity", "classic"]', '["indulgent", "nostalgic"]', '["dairy", "nuts"]', 85, False, False, 0, "classic banana split"),
            ("FF095", "Cinnamon Roll", "Desserts", "Warm cinnamon roll with cream cheese icing", '["cinnamon roll", "cream cheese icing"]', 4.99, 420, "3-5 mins", '["warm", "cinnamon"]', '["comfort", "indulgent"]', '["gluten", "dairy", "eggs"]', 83, False, False, 0, "warm cinnamon roll"),

            # Salads & Healthy Options (5 items)
            ("FF096", "Caesar Garden Salad", "Salads & Healthy Options", "Crisp romaine with parmesan and croutons", '["romaine lettuce", "parmesan", "croutons", "caesar dressing"]', 9.99, 280, "5-7 mins", '["fresh", "classic"]', '["light", "satisfying"]', '["gluten", "dairy"]', 75, False, False, 1, "fresh caesar salad"),
            ("FF097", "Quinoa Power Bowl", "Salads & Healthy Options", "Quinoa with roasted vegetables and tahini dressing", '["quinoa", "roasted vegetables", "tahini", "mixed greens"]', 12.99, 420, "8-10 mins", '["healthy", "vegan"]', '["energizing", "guilt-free"]', '["sesame"]', 72, False, False, 1, "healthy quinoa power bowl"),
            ("FF098", "Greek Salad", "Salads & Healthy Options", "Fresh vegetables with feta and olives", '["cucumbers", "tomatoes", "feta", "olives", "olive oil"]', 10.99, 320, "5-7 mins", '["mediterranean", "fresh"]', '["light", "satisfying"]', '["dairy"]', 76, False, False, 1, "greek salad"),
            ("FF099", "Grilled Chicken Salad", "Salads & Healthy Options", "Mixed greens with grilled chicken breast", '["mixed greens", "grilled chicken", "vegetables", "vinaigrette"]', 11.99, 350, "7-9 mins", '["protein", "healthy"]', '["satisfying", "guilt-free"]', '["none"]', 78, False, False, 1, "grilled chicken salad"),
            ("FF100", "Asian Sesame Salad", "Salads & Healthy Options", "Mixed greens with sesame dressing and almonds", '["mixed greens", "sesame dressing", "almonds", "mandarin oranges"]', 10.49, 290, "5-7 mins", '["asian", "fresh"]', '["light", "satisfying"]', '["nuts", "sesame"]', 74, False, False, 1, "asian sesame salad"),
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO products (product_id, name, category, description, ingredients, 
                                price, calories, prep_time, dietary_tags, mood_tags, 
                                allergens, popularity_score, chef_special, limited_time, 
                                spice_level, image_prompt)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', products)
        
        conn.commit()
        
    except Exception as e:
        st.error(f"Error populating sample data: {str(e)}")

# Interest Score Calculator
class InterestScoreCalculator:
    def __init__(self):
        self.engagement_factors = {
            'specific_preferences': 15,
            'dietary_restrictions': 10,
            'budget_mention': 5,
            'mood_indication': 20,
            'question_asking': 10,
            'enthusiasm_words': 8,
            'price_inquiry': 25,
            'order_intent': 30,
        }
        
        self.negative_factors = {
            'hesitation': -10,
            'budget_concern': -15,
            'dietary_conflict': -20,
            'rejection': -25,
            'delay_response': -5,
        }
    
    def calculate_score(self, user_message, conversation_history=None):
        score = 50  # Base score
        message_lower = user_message.lower()
        
        # Check for engagement factors
        if any(word in message_lower for word in ['love', 'want', 'craving', 'hungry', 'delicious']):
            score += self.engagement_factors['specific_preferences']
        
        if any(word in message_lower for word in ['vegetarian', 'vegan', 'gluten-free', 'dairy-free', 'keto', 'healthy']):
            score += self.engagement_factors['dietary_restrictions']
        
        if any(word in message_lower for word in ['budget', 'under', 'less than', 'cheap', 'affordable', '$']):
            score += self.engagement_factors['budget_mention']
        
        if any(word in message_lower for word in ['spicy', 'adventurous', 'comfort', 'fresh', 'mood']):
            score += self.engagement_factors['mood_indication']
        
        if '?' in message_lower:
            score += self.engagement_factors['question_asking']
        
        if any(word in message_lower for word in ['amazing', 'perfect', 'great', 'awesome', 'fantastic', 'love it']):
            score += self.engagement_factors['enthusiasm_words']
        
        if any(word in message_lower for word in ['price', 'cost', 'how much', 'expensive']):
            score += self.engagement_factors['price_inquiry']
        
        if any(word in message_lower for word in ['take it', 'order', 'add to cart', 'buy', 'get', 'yes']):
            score += self.engagement_factors['order_intent']
        
        # Check for negative factors
        if any(word in message_lower for word in ['maybe', 'not sure', 'unsure', 'think about it']):
            score += self.negative_factors['hesitation']
        
        if any(word in message_lower for word in ['too expensive', 'too much', 'costly', 'pricey']):
            score += self.negative_factors['budget_concern']
        
        if any(word in message_lower for word in ['no thanks', 'not interested', 'dont want', "don't want"]):
            score += self.negative_factors['rejection']
        
        return max(0, min(100, score))

# Product Search Engine
def search_products(conn, query=None, category=None, max_price=None, dietary_tags=None, mood_tags=None, limit=5):
    if conn is None:
        return []
        
    try:
        cursor = conn.cursor()
        
        base_query = "SELECT * FROM products WHERE 1=1"
        params = []
        
        if category:
            base_query += " AND category = ?"
            params.append(category)
        
        if max_price:
            base_query += " AND price <= ?"
            params.append(max_price)
        
        if dietary_tags:
            for tag in dietary_tags:
                base_query += " AND dietary_tags LIKE ?"
                params.append(f'%{tag}%')
        
        if mood_tags:
            for tag in mood_tags:
                base_query += " AND mood_tags LIKE ?"
                params.append(f'%{tag}%')
        
        if query:
            base_query += " AND (name LIKE ? OR description LIKE ?)"
            params.extend([f'%{query}%', f'%{query}%'])
        
        base_query += " ORDER BY popularity_score DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(base_query, params)
        return cursor.fetchall()
    except Exception as e:
        st.error(f"Error searching products: {str(e)}")
        return []

# AI Chat Function with better error handling
def get_ai_response(user_message, conversation_history, interest_score, recommended_products=None):
    system_prompt = f"""
You are FoodieBot, an enthusiastic AI assistant for a fast food restaurant. 
Current user interest score: {interest_score}%

Guidelines:
- Be conversational, friendly, and enthusiastic about food
- Ask about food preferences, mood, budget if not mentioned
- Recommend products naturally based on user preferences
- If products are provided, mention them specifically with prices and brief descriptions
- Keep responses concise but engaging (2-3 sentences max)
- Use the interest score to gauge enthusiasm level
- Focus on helping the user find something they'll love

Previous conversation context: {str(conversation_history[-2:]) if conversation_history else 'None'}
"""
    
    product_context = ""
    if recommended_products:
        product_context = "\n\nRecommended products to mention:\n"
        for product in recommended_products[:3]:
            product_context += f"- {product[1]} (${product[5]:.2f}) - {product[3]}\n"
    
    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": system_prompt + product_context},
                {"role": "user", "content": user_message}
            ],
            max_tokens=200,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"I'm having trouble with my AI connection right now, but I'd love to help you find something delicious! What kind of food are you in the mood for today? 🍔🍕"

# Streamlit App
def main():
    st.set_page_config(
        page_title="FoodieBot", 
        page_icon="🍔", 
        layout="wide",
        initial_sidebar_state="collapsed"
    )
    
    # Custom CSS for better styling
    st.markdown("""
    <style>
    .main-header {
        text-align: center;
        color: #FF6B35;
        font-size: 2.5rem;
        margin-bottom: 1rem;
    }
    .metric-card {
        background: #0000;
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #FF6B35;
        margin: 0.5rem 0;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Initialize database
    conn = init_database()
    if conn:
        populate_sample_data(conn)
    
    # Title
    st.markdown('<h1 class="main-header">🍔 FoodieBot - AI Food Recommendation System</h1>', unsafe_allow_html=True)
    st.markdown("*Your friendly AI assistant for delicious fast food recommendations!*")
    
    # Initialize session state
    if 'conversation_history' not in st.session_state:
        st.session_state.conversation_history = []
    if 'interest_score' not in st.session_state:
        st.session_state.interest_score = 50
    if 'session_id' not in st.session_state:
        st.session_state.session_id = str(int(time.time()))
    
    # Create columns
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("💬 Chat with FoodieBot")
        
        # Display conversation
        for msg in st.session_state.conversation_history:
            with st.chat_message("user"):
                st.write(msg['user'])
            with st.chat_message("assistant"):
                st.write(msg['bot'])
                if msg.get('score'):
                    st.caption(f"Interest Score: {msg['score']}%")
        
        # Chat input
        user_input = st.chat_input("What are you craving today? 🍕🍔🌮")
        
        if user_input:
            # Calculate interest score
            calculator = InterestScoreCalculator()
            interest_score = calculator.calculate_score(user_input, st.session_state.conversation_history)
            st.session_state.interest_score = interest_score
            
            # Search for relevant products based on user input
            keywords = re.findall(r'\b\w+\b', user_input.lower())
            food_keywords = [w for w in keywords if w in [
                'spicy', 'burger', 'pizza', 'chicken', 'taco', 'fries', 'sweet', 'healthy',
                'vegetarian', 'beef', 'cheese', 'bacon', 'wings', 'salad', 'shake', 'dessert'
            ]]
            
            # Extract price preferences
            max_price = None
            price_match = re.search(r'under\s+\$?(\d+)', user_input.lower())
            if price_match:
                max_price = float(price_match.group(1))
            
            # Extract dietary preferences
            dietary_tags = []
            if any(word in user_input.lower() for word in ['vegetarian', 'veggie']):
                dietary_tags.append('vegetarian')
            if 'vegan' in user_input.lower():
                dietary_tags.append('vegan')
            if 'healthy' in user_input.lower():
                dietary_tags.append('healthy')
            if 'spicy' in user_input.lower():
                dietary_tags.append('spicy')
            
            recommended_products = search_products(
                conn, 
                query=' '.join(food_keywords) if food_keywords else None,
                max_price=max_price,
                dietary_tags=dietary_tags if dietary_tags else None,
                limit=3
            )
            
            # Get AI response
            ai_response = get_ai_response(
                user_input, 
                st.session_state.conversation_history,
                interest_score,
                recommended_products
            )
            
            # Save conversation to database
            if conn:
                try:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO conversations (user_message, bot_response, interest_score, timestamp, session_id)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (user_input, ai_response, interest_score, datetime.now(), st.session_state.session_id))
                    conn.commit()
                except Exception as e:
                    st.error(f"Database error: {str(e)}")
            
            # Update conversation history
            st.session_state.conversation_history.append({
                'user': user_input,
                'bot': ai_response,
                'score': interest_score
            })
            
            st.rerun()
    
    with col2:
        st.subheader("📊 Analytics Dashboard")
        
        # Interest Score with color coding
        score_color = "🟢" if st.session_state.interest_score >= 70 else "🟡" if st.session_state.interest_score >= 40 else "🔴"
        st.markdown(f"""
        <div class="metric-card">
            <h3>{score_color} Interest Score</h3>
            <h2>{st.session_state.interest_score}%</h2>
        </div>
        """, unsafe_allow_html=True)
        
        st.progress(st.session_state.interest_score / 100)
        
        # Product recommendations
        st.subheader("🏆 Top Recommendations")
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT name, price, category, chef_special FROM products ORDER BY popularity_score DESC LIMIT 5")
                top_products = cursor.fetchall()
                
                for product in top_products:
                    special_badge = "⭐ " if product[3] else ""
                    st.markdown(f"🍽️ **{special_badge}{product[0]}**  \n${product[1]:.2f} • {product[2]}")
            except Exception as e:
                st.error(f"Error loading recommendations: {str(e)}")
        
        # Analytics
        st.subheader("📈 Session Stats")
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM products")
                product_count = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM conversations WHERE session_id = ?", (st.session_state.session_id,))
                conversation_count = cursor.fetchone()[0]
                
                col_a, col_b = st.columns(2)
                with col_a:
                    st.metric("Total Products", product_count)
                with col_b:
                    st.metric("Messages", conversation_count)
                
                # Category breakdown
                cursor.execute("SELECT category, COUNT(*) FROM products GROUP BY category ORDER BY COUNT(*) DESC")
                categories = cursor.fetchall()
                st.subheader("🗂️ Menu Categories")
                for cat, count in categories:
                    st.write(f"• **{cat}**: {count} items")
                    
            except Exception as e:
                st.error(f"Error loading stats: {str(e)}")
        
        # Clear conversation button
        if st.button("🔄 Start New Conversation", type="secondary"):
            st.session_state.conversation_history = []
            st.session_state.interest_score = 50
            st.session_state.session_id = str(int(time.time()))
            st.rerun()

if __name__ == "__main__":
    main()
