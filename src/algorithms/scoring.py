"""Individual scoring: how suitable is each restaurant for ONE user (scale 1-5)."""
import pandas as pd

from ..config import WEIGHTS
from .matching import distance_km


def cuisine_match(wanted, cuisine_set):
    """True if any wanted cuisine matches (so 'indian' also matches 'south indian')."""
    return any(w in c or c in w for w in wanted for c in cuisine_set)


def _cuisine(df, user):
    wanted = {c.lower().strip() for c in user.get("cuisines", [])}
    if not wanted:
        return pd.Series(0.5, index=df.index)
    return df["cuisine_set"].apply(lambda s: 1.0 if cuisine_match(wanted, s) else 0.0)


def _budget(df, user):
    budget = user.get("budget")                  # maximum acceptable price level (1-3)
    if budget is None:
        return pd.Series(0.5, index=df.index)
    over = (df["price_level"] - budget).clip(lower=0)
    return (1 - 0.5 * over).clip(0, 1)


def _rating(df, user):
    comp = df["rating"] / 5.0
    min_rating = user.get("min_rating")
    if min_rating is not None:
        comp = comp.where(df["rating"] >= min_rating, comp * 0.5)
    return comp


def _text_match(df, column, wanted):
    wanted = str(wanted).lower().strip() if wanted else ""
    if not wanted:
        return pd.Series(0.5, index=df.index)
    hit = df[column].str.contains(wanted, regex=False, na=False)
    return hit.map({True: 1.0, False: 0.3})


def _distance(df, user):
    dist = distance_km(df, user)
    if dist is not None:
        limit = user.get("max_distance_km", 10)
        return (1 - dist / limit).clip(0, 1).fillna(0)
    place = str(user.get("location", "")).lower().strip()
    if place:
        hit = df["location"].str.contains(place, regex=False, na=False)
        return hit.map({True: 1.0, False: 0.4})
    return pd.Series(0.5, index=df.index)


def individual_scores(df, user):
    """Weighted score in [1, 5] for every restaurant, for one user."""
    weights = {**WEIGHTS, **user.get("weights", {})}
    total = sum(weights.values())
    components = {
        "cuisine": _cuisine(df, user),
        "budget": _budget(df, user),
        "rating": _rating(df, user),
        "popularity": df["popularity"],
        "ambience": _text_match(df, "ambience", user.get("ambience")),
        "meal": _text_match(df, "meal_type", user.get("meal_type")),
        "distance": _distance(df, user),
    }
    combined = sum(weights[k] * components[k] for k in components) / total
    return 1 + 4 * combined


def score_matrix(df, users):
    """Rows = restaurant_id, columns = user names."""
    names = [u["name"] for u in users]
    if len(set(names)) != len(names):
        raise ValueError("Each user needs a unique 'name'.")
    matrix = pd.DataFrame({u["name"]: individual_scores(df, u).values for u in users},
                          index=df["restaurant_id"].values)
    matrix.index.name = "restaurant_id"
    return matrix
