"""Central settings for the HITHarmony ML engine."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATASETS_DIR = DATA_DIR / "datasets"
DATABASE_DIR = DATA_DIR / "database"
RESULTS_DIR = DATA_DIR / "results"
ASSETS_DIR = ROOT / "assets"

DATA_PATH = DATASETS_DIR / "restaurant_dataset.xlsx"
PROCESSED_PATH = DATASETS_DIR / "restaurants_clean.csv"
DB_PATH = DATABASE_DIR / "hitharmony.db"

# Your column name (lower-cased, letters/digits only) -> standard name used in the code.
# If your Excel headers differ, add them to the alias lists.
COLUMN_ALIASES = {
    "restaurant_id": ["restaurantid", "id", "restid"],
    "name": ["restaurantname", "name"],
    "cuisine": ["cuisine", "cuisines", "cuisinetype"],
    "price_level": ["pricerange", "price", "pricelevel", "cost"],
    "rating": ["rating", "ratings", "avgrating", "aggregaterating"],
    "num_reviews": ["numberofreviews", "numreviews", "reviews", "reviewcount", "votes"],
    "location": ["location", "area", "city", "address"],
    "vegetarian": ["vegetarian", "veg", "vegetarianfriendly"],
    "vegan": ["vegan", "veganfriendly"],
    "ambience": ["ambience", "ambiance", "atmosphere"],
    "meal_type": ["mealtype", "meal", "meals"],
    "delivery": ["delivery", "homedelivery"],
    "parking": ["parking", "parkingavailable"],
    "opening_hours": ["openinghours", "hours", "timings"],
    "lat": ["latitude", "lat"],
    "lon": ["longitude", "lon", "lng"],
}

REQUIRED_COLUMNS = ["name", "cuisine", "price_level", "rating"]

# Text price labels -> level (1 = cheap, 3 = expensive). Numeric prices are handled automatically.
PRICE_MAP = {
    "low": 1, "cheap": 1, "budget": 1, "$": 1, "₹": 1,
    "medium": 2, "moderate": 2, "mid": 2, "$$": 2, "₹₹": 2,
    "high": 3, "expensive": 3, "premium": 3, "$$$": 3, "$$$$": 3, "₹₹₹": 3,
}

TRUE_VALUES = {"yes", "y", "true", "t", "1", "available", "veg"}

# How much each factor contributes to one user's score for one restaurant (sums to 1).
WEIGHTS = {
    "cuisine": 0.25,
    "budget": 0.20,
    "rating": 0.20,
    "popularity": 0.05,
    "ambience": 0.10,
    "meal": 0.10,
    "distance": 0.10,
}

# FinalScore = GroupScore * (ALPHA + (1 - ALPHA) * Fairness)
# ALPHA = 1 ignores fairness; lower ALPHA punishes unequal satisfaction more.
ALPHA = 0.6
TOP_K = 5