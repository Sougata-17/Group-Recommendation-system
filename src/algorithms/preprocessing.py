"""Load restaurant_dataset.xlsx and turn it into a clean, standard DataFrame."""
import re
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import (COLUMN_ALIASES, DATA_PATH, PRICE_MAP, PROCESSED_PATH,
                      REQUIRED_COLUMNS, TRUE_VALUES)


def _norm(text):
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _rename_columns(df):
    lookup = {_norm(c): c for c in df.columns}
    rename = {}
    for std, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lookup:
                rename[lookup[alias]] = std
                break
    df = df.rename(columns=rename)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing columns {missing}. Columns found: {list(df.columns)}. "
            "Add your header names to COLUMN_ALIASES in config.py."
        )
    return df


def _text(series):
    return series.fillna("").astype(str).str.strip().str.lower()


def _to_bool(series):
    return _text(series).isin(TRUE_VALUES)


def _price_to_level(series):
    """Convert any price column to levels 1..3 (or 1..4 if the data already uses them)."""
    mapped = _text(series).map(PRICE_MAP)
    if mapped.notna().mean() > 0.8:
        return mapped.fillna(2).astype(int)

    num = pd.to_numeric(series.astype(str).str.extract(r"(\d+(?:\.\d+)?)")[0], errors="coerce")
    if num.notna().mean() > 0.8:
        valid = num.dropna()
        if valid.between(1, 4).all() and valid.nunique() <= 4:
            return num.fillna(2).round().astype(int)
        level = pd.qcut(num.rank(method="first"), 3, labels=[1, 2, 3])
        return level.astype(float).fillna(2).astype(int)
    return pd.Series(2, index=series.index)


def _split_set(series):
    return _text(series).apply(
        lambda s: frozenset(p.strip() for p in re.split(r"[,/;|&]", s) if p.strip())
    )


def clean_restaurants(raw):
    df = _rename_columns(raw.copy())

    if "restaurant_id" not in df.columns:
        df["restaurant_id"] = [f"R{i + 1}" for i in range(len(df))]
    df["restaurant_id"] = df["restaurant_id"].astype(str).str.strip()
    df = df.drop_duplicates(subset="restaurant_id").dropna(subset=["name"])

    df["name"] = df["name"].astype(str).str.strip()
    for col in ["cuisine", "location", "ambience", "meal_type", "opening_hours"]:
        df[col] = _text(df[col]) if col in df.columns else ""

    rating = pd.to_numeric(df["rating"], errors="coerce")
    if rating.max() > 5:                       # e.g. a 10-point scale
        rating = rating / rating.max() * 5
    df["rating"] = rating.clip(0, 5).fillna(rating.median())

    reviews = pd.to_numeric(df["num_reviews"], errors="coerce") if "num_reviews" in df.columns else 0
    df["num_reviews"] = pd.Series(reviews, index=df.index).fillna(0).clip(lower=0)

    df["price_level"] = _price_to_level(df["price_level"])

    for col in ["vegetarian", "vegan", "delivery", "parking"]:
        df[col] = _to_bool(df[col]) if col in df.columns else False
    df["vegetarian"] = df["vegetarian"] | df["vegan"]       # vegan places are vegetarian-friendly

    df["cuisine_set"] = _split_set(df["cuisine"])

    for col in ["lat", "lon"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    log_rev = np.log1p(df["num_reviews"])
    span = log_rev.max() - log_rev.min()
    df["popularity"] = (log_rev - log_rev.min()) / span if span > 0 else 0.5

    return df.reset_index(drop=True)


def _read_table(path):
    """Read the file and find the real header row (skips title rows like 'Restaurant Dataset')."""
    path = Path(path)
    if path.suffix.lower() in {".xlsx", ".xls"}:
        raw = pd.read_excel(path, header=None)
    else:
        raw = pd.read_csv(path, header=None)

    known = {alias for aliases in COLUMN_ALIASES.values() for alias in aliases}
    header_row = 0
    for i in range(min(len(raw), 20)):
        hits = sum(_norm(v) in known for v in raw.iloc[i].dropna())
        if hits >= 3:
            header_row = i
            break

    table = raw.iloc[header_row + 1:].reset_index(drop=True)
    table.columns = [str(v).strip() for v in raw.iloc[header_row]]
    table = table.dropna(how="all")
    return table.loc[:, [c.lower() != "nan" for c in table.columns]]


def load_restaurants(path=DATA_PATH, save=True):
    df = clean_restaurants(_read_table(path))
    if save:
        out = df.assign(cuisine_set=df["cuisine_set"].apply(lambda s: ", ".join(sorted(s))))
        PROCESSED_PATH.parent.mkdir(parents=True, exist_ok=True)
        try:
            out.to_csv(PROCESSED_PATH, index=False)
        except OSError:
            print(f"Warning: could not write {PROCESSED_PATH.name} "
                  "(is it open in Excel?). Close it to refresh the file. Continuing without saving.")
    return df


if __name__ == "__main__":
    data = load_restaurants()
    print(data.head())
    print(f"\n{len(data)} restaurants loaded.")