"""Evaluation: simulate many random groups and compare recommendation strategies.

Run from the project root:
    python evaluation/evaluate.py                 # 100 groups per group size
    python evaluation/evaluate.py --groups 300    # more groups, smoother results
    (or: python -m evaluation.evaluate)

CSV outputs go to  data/results/  and PNG graphs go to  assets/.
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use("Agg")                     # save images without opening a window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import ALPHA, ASSETS_DIR, RESULTS_DIR, TOP_K
from src.algorithms.matching import apply_hard_constraints
from src.algorithms.preprocessing import load_restaurants
from src.algorithms.ranker import final_scores
from src.algorithms.scoring import score_matrix

GROUP_SIZES = [2, 3, 4, 5, 6]
SATISFIED_AT = 0.70                       # a member counts as "satisfied" at 70% (3.5 / 5)


def build_configs(alpha):
    """(label, method, alpha). 'random' and 'top_rated' are simple baselines."""
    return [
        ("Random", "random", None),
        ("Top rated", "top_rated", None),
        ("Average (no fairness)", "average", 1.0),
        ("Average + fairness", "average", alpha),
        ("Least Misery + fairness", "least_misery", alpha),
        ("Most Pleasure + fairness", "most_pleasure", alpha),
        ("Borda + fairness", "borda", alpha),
    ]


def value_pools(df):
    cuisines = sorted({c for s in df["cuisine_set"] for c in s})
    ambience = sorted(a for a in df["ambience"].unique() if a)
    meals = sorted({m.strip() for v in df["meal_type"] for m in v.split(",") if m.strip()})
    return cuisines, ambience, meals


def random_user(rng, idx, pools, max_price):
    cuisines, ambience, meals = pools
    k = int(rng.integers(1, 4))
    user = {
        "name": f"U{idx + 1}",
        "cuisines": [str(c) for c in rng.choice(cuisines, size=min(k, len(cuisines)), replace=False)],
        "budget": int(rng.integers(1, max_price + 1)),
    }
    if rng.random() < 0.5:
        user["min_rating"] = float(rng.choice([3.5, 4.0, 4.5]))
    if ambience and rng.random() < 0.6:
        user["ambience"] = str(rng.choice(ambience))
    if meals and rng.random() < 0.6:
        user["meal_type"] = str(rng.choice(meals))
    if rng.random() < 0.2:
        user["diet"] = "vegetarian"
    return user


def pick_restaurant(matrix, eligible, method, alpha, rng):
    if method == "random":
        return rng.choice(matrix.index)
    if method == "top_rated":
        return eligible.set_index("restaurant_id")["rating"].idxmax()
    return final_scores(matrix, method, alpha)["FinalScore"].idxmax()


def measure(matrix, restaurant_id):
    sat = matrix.loc[restaurant_id] / 5.0
    return {
        "avg_satisfaction": sat.mean(),
        "min_satisfaction": sat.min(),
        "fairness": 1 - (sat.max() - sat.min()),
        "jain": (sat.sum() ** 2) / (len(sat) * (sat ** 2).sum()),
        "pct_satisfied": (sat >= SATISFIED_AT).mean(),
    }


def run(df, groups_per_size, alpha, seed):
    rng = np.random.default_rng(seed)
    pools = value_pools(df)
    max_price = int(df["price_level"].max())
    configs = build_configs(alpha)
    rows, skipped = [], 0

    for size in GROUP_SIZES:
        for g in range(groups_per_size):
            users = [random_user(rng, i, pools, max_price) for i in range(size)]
            eligible, _ = apply_hard_constraints(df, users)
            if len(eligible) < TOP_K:
                skipped += 1
                continue
            matrix = score_matrix(eligible, users)
            for label, method, a in configs:
                rid = pick_restaurant(matrix, eligible, method, a, rng)
                rows.append({"group_size": size, "group_id": g, "strategy": label,
                             **measure(matrix, rid)})
    return pd.DataFrame(rows), [c[0] for c in configs], skipped


def plot_overall(summary, order, path):
    metrics = ["avg_satisfaction", "min_satisfaction", "fairness"]
    titles = ["Average satisfaction", "Minimum satisfaction (least happy member)", "Fairness"]
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), sharey=True)
    for ax, m, t in zip(axes, metrics, titles):
        vals = summary.loc[order, m]
        ax.barh(order, vals)
        ax.set_title(t, fontsize=11)
        ax.set_xlim(0, 1)
        ax.invert_yaxis()
        for y, v in enumerate(vals):
            ax.text(v + 0.01, y, f"{v:.2f}", va="center", fontsize=8)
    fig.suptitle("Strategy comparison (mean over simulated groups, Top-1 recommendation)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_by_size(raw, order, path):
    metrics = ["avg_satisfaction", "min_satisfaction", "fairness"]
    titles = ["Average satisfaction", "Minimum satisfaction", "Fairness"]
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
    for ax, m, t in zip(axes, metrics, titles):
        pivot = raw.pivot_table(index="group_size", columns="strategy", values=m, aggfunc="mean")
        for s in order:
            ax.plot(pivot.index, pivot[s], marker="o", label=s)
        ax.set_title(t)
        ax.set_xlabel("Group size")
        ax.set_xticks(GROUP_SIZES)
    axes[0].legend(fontsize=7)
    fig.suptitle("Effect of group size")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--groups", type=int, default=100, help="random groups per group size")
    parser.add_argument("--alpha", type=float, default=ALPHA)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)

    df = load_restaurants(save=False)
    print(f"{len(df)} restaurants | {args.groups} groups x {len(GROUP_SIZES)} sizes | "
          f"alpha={args.alpha} | seed={args.seed}")

    raw, order, skipped = run(df, args.groups, args.alpha, args.seed)
    if skipped:
        print(f"Skipped {skipped} groups (hard constraints left too few restaurants).")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    metric_cols = ["avg_satisfaction", "min_satisfaction", "fairness", "jain", "pct_satisfied"]

    overall = raw.groupby("strategy")[metric_cols].mean().loc[order]
    by_size = raw.groupby(["group_size", "strategy"])[metric_cols].mean().round(3)

    raw.to_csv(RESULTS_DIR / "raw_results.csv", index=False)
    overall.round(3).to_csv(RESULTS_DIR / "summary_overall.csv")
    by_size.to_csv(RESULTS_DIR / "summary_by_group_size.csv")
    plot_overall(overall, order, ASSETS_DIR / "strategy_comparison.png")
    plot_by_size(raw, order, ASSETS_DIR / "group_size_effect.png")

    print("\nOverall (mean over all groups):\n")
    print(overall.round(3))
    print(f"\nSaved tables to: {RESULTS_DIR}")
    print(f"Saved graphs to: {ASSETS_DIR}")


if __name__ == "__main__":
    main()