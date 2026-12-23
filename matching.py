"""Hard constraints: restaurants that break these are removed before scoring."""
import numpy as np
import pandas as pd


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def distance_km(df, user):
    """Distance from the user to every restaurant, or None if coordinates are unavailable."""
    if {"lat", "lon"} <= set(df.columns) and user.get("lat") is not None and user.get("lon") is not None:
        return pd.Series(haversine_km(user["lat"], user["lon"], df["lat"], df["lon"]), index=df.index)
    return None


def apply_hard_constraints(df, users):
    """Return (eligible_restaurants, notes). Any member's strict need applies to the whole group."""
    mask = pd.Series(True, index=df.index)
    notes = []

    diets = {str(u.get("diet", "none")).lower() for u in users}
    if "vegan" in diets:
        mask &= df["vegan"]
        notes.append("Vegan restaurants only (a member is vegan).")
    elif "vegetarian" in diets:
        mask &= df["vegetarian"]
        notes.append("Vegetarian-friendly restaurants only (a member is vegetarian).")

    for u in users:
        limit = u.get("max_distance_km")
        dist = distance_km(df, u)
        if limit is not None and dist is not None:
            mask &= dist.fillna(np.inf) <= limit
            notes.append(f"{u['name']}: within {limit} km.")

    return df[mask], notes
