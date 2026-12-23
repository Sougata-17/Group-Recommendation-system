"""Full pipeline: constraints -> individual scores -> aggregation -> fairness -> Top K."""
import pandas as pd

from .aggregation import AGGREGATORS
from ..config import ALPHA, TOP_K
from .fairness import gap_fairness, jain_index, satisfaction
from .matching import apply_hard_constraints
from .scoring import score_matrix

INFO_COLUMNS = ["name", "cuisine", "price_level", "rating", "location"]


def final_scores(matrix, method="average", alpha=ALPHA):
    """From a score matrix (restaurants x users) to GroupScore, Fairness, Jain and FinalScore."""
    if method not in AGGREGATORS:
        raise ValueError(f"method must be one of {list(AGGREGATORS)}")
    sat = satisfaction(matrix)

    group = AGGREGATORS[method](matrix)
    if method != "borda":
        group = group / 5.0                      # bring 1-5 scores to 0-1

    out = pd.DataFrame({
        "GroupScore": group,
        "Fairness": gap_fairness(sat),
        "Jain": jain_index(sat),
    })
    # Fairness scales the group score instead of being added to it, so a restaurant that is
    # equally mediocre for everyone cannot beat one that most of the group actually likes.
    out["FinalScore"] = out["GroupScore"] * (alpha + (1 - alpha) * out["Fairness"])
    return out


def recommend_group(df, users, method="average", alpha=ALPHA, top_k=TOP_K):
    """Returns (result_dataframe, notes). Result is empty if no restaurant passes the hard constraints."""
    if method not in AGGREGATORS:
        raise ValueError(f"method must be one of {list(AGGREGATORS)}")

    eligible, notes = apply_hard_constraints(df, users)
    if eligible.empty:
        return eligible, notes + ["No restaurant satisfies all hard constraints."]

    matrix = score_matrix(eligible, users)
    scored = final_scores(matrix, method, alpha)

    result = eligible.set_index("restaurant_id")[INFO_COLUMNS].join(matrix.round(2)).join(scored)
    result = result.sort_values("FinalScore", ascending=False).head(top_k)
    result.insert(0, "Rank", range(1, len(result) + 1))
    return result, notes


def compare_methods(df, users, top_k=TOP_K, alpha=ALPHA):
    """Top K restaurant names chosen by each aggregation method (useful for the report)."""
    cols = {}
    for method in AGGREGATORS:
        res, _ = recommend_group(df, users, method=method, alpha=alpha, top_k=top_k)
        cols[method] = list(res["name"]) if not res.empty else []
    return pd.DataFrame({k: pd.Series(v) for k, v in cols.items()}).rename(lambda i: f"Rank {i + 1}")