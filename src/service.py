"""Connects the ML engine to the API: runs a recommendation and shapes the JSON response."""
import pandas as pd

from .algorithms.explain import explain_all
from .algorithms.ranker import recommend_group


def _num(value):
    return None if pd.isna(value) else float(value)


def run_recommendation(df, users, method, alpha, top_k):
    """users: list of plain dicts (the engine's format). Returns a JSON-ready dict."""
    result, notes = recommend_group(df, users, method=method, alpha=alpha, top_k=top_k)
    base = {"method": method, "alpha": alpha, "notes": notes, "recommendations": []}
    if result.empty:
        return base

    explanations = explain_all(result, users, df)
    coords = df.set_index("restaurant_id")
    names = [u["name"] for u in users]

    for rid, row in result.iterrows():
        base["recommendations"].append({
            "rank": int(row["Rank"]),
            "restaurant_id": str(rid),
            "name": row["name"],
            "cuisine": row["cuisine"],
            "price_level": int(row["price_level"]),
            "rating": float(row["rating"]),
            "location": row["location"] or None,
            "lat": _num(coords.at[rid, "lat"]) if "lat" in coords.columns else None,
            "lon": _num(coords.at[rid, "lon"]) if "lon" in coords.columns else None,
            "user_scores": {n: round(float(row[n]), 2) for n in names},
            "group_score": round(float(row["GroupScore"]), 3),
            "fairness": round(float(row["Fairness"]), 3),
            "final_score": round(float(row["FinalScore"]), 3),
            "explanation": explanations[rid],
        })
    return base


def dropdown_options(df):
    """Values the frontend can offer in its preference form."""
    return {
        "cuisines": sorted({c for s in df["cuisine_set"] for c in s}),
        "ambience": sorted(a for a in df["ambience"].unique() if a),
        "meal_types": sorted({m.strip() for v in df["meal_type"] for m in v.split(",") if m.strip()}),
        "price_levels": sorted(int(p) for p in df["price_level"].unique()),
        "diets": ["none", "vegetarian", "vegan"],
        "methods": ["average", "least_misery", "most_pleasure", "borda"],
    }