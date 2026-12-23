"""Run from the project root: python scripts/run_demo.py  (or python -m scripts.run_demo)"""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from src.algorithms.explain import explain_all
from src.algorithms.preprocessing import load_restaurants
from src.algorithms.ranker import compare_methods, recommend_group


def place_users_near_data(df, users):
    """
    Demo only: put each user a little away from the middle
    of the restaurants.

    In the real app, users should provide their own
    latitude/longitude.
    """

    if not {"lat", "lon"} <= set(df.columns):
        return users

    lat0 = df["lat"].median()
    lon0 = df["lon"].median()

    offsets = [
        (0.00, 0.00),
        (0.01, 0.01),
        (-0.01, 0.01),
        (0.02, -0.02),
    ]

    placed = []

    for user, (dlat, dlon) in zip(users, offsets):
        placed.append({
            **user,
            "lat": lat0 + dlat,
            "lon": lon0 + dlon,
        })

    return placed


if __name__ == "__main__":

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)

    # Load restaurant dataset
    df = load_restaurants(save=False)

    # =========================================================
    # REAL DATASET USER PREFERENCES
    # =========================================================

    USERS = [
        {
            "name": "User1",
            "cuisines": ["north indian", "biryani"],
            "budget": 3,
            "min_rating": 4.0,
            "ambience": "casual dining",
            "meal_type": "dinner",
        },
        {
            "name": "User2",
            "cuisines": ["south indian", "north indian"],
            "diet": "vegetarian",
            "budget": 2,
            "ambience": "family friendly",
        },
        {
            "name": "User3",
            "cuisines": ["chinese", "japanese"],
            "budget": 1,
            "meal_type": "lunch",
        },
        {
            "name": "User4",
            "cuisines": ["continental", "italian"],
            "budget": 2,
            "ambience": "cafe",
            "max_distance_km": 15,
        },
    ]

    print(f"Loaded {len(df)} restaurants\n")

    # =========================================================
    # GROUP RECOMMENDATION
    # =========================================================

    result, notes = recommend_group(
        df,
        USERS,
        method="average",
    )

    print("Constraints:", notes)
    print()

    print("Recommended Restaurants:")
    print(result.round(3))
    print()

    # =========================================================
    # EXPLANATIONS
    # =========================================================

    print("Explanations:")

    explanations = explain_all(
        result,
        USERS,
        df,
    )

    for text in explanations.values():
        print("-", text)

    # =========================================================
    # COMPARE AGGREGATION METHODS
    # =========================================================

    print("\nTop 5 by each aggregation method:")

    comparison = compare_methods(
        df,
        USERS,
    )

    print(comparison)