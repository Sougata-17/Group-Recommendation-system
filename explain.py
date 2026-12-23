"""Plain-language explanations for recommended restaurants."""
from .scoring import cuisine_match


def explain(restaurant_id, result, users, df):
    row = result.loc[restaurant_id]
    rest = df.set_index("restaurant_id").loc[restaurant_id]
    names = [u["name"] for u in users]
    sat = row[names].astype(float) / 5.0
    n = len(users)

    parts = [f"{row['name']} is ranked #{int(row['Rank'])} with a final score of {row['FinalScore']:.2f}."]
    parts.append(
        f"Average satisfaction is {sat.mean():.0%}; the happiest member ({sat.idxmax()}) is at "
        f"{sat.max():.0%} and the least happy ({sat.idxmin()}) at {sat.min():.0%} "
        f"(fairness {row['Fairness']:.2f})."
    )

    with_cuisine = [u for u in users if u.get("cuisines")]
    if with_cuisine:
        ok = sum(1 for u in with_cuisine if cuisine_match({c.lower() for c in u["cuisines"]}, rest["cuisine_set"]))
        parts.append(f"It serves a cuisine preferred by {ok} of {len(with_cuisine)} members who stated one.")

    with_budget = [u for u in users if u.get("budget") is not None]
    if with_budget:
        ok = sum(1 for u in with_budget if rest["price_level"] <= u["budget"])
        parts.append(f"It is within budget for {ok} of {len(with_budget)} members.")

    diets = {str(u.get("diet", "none")).lower() for u in users} - {"none"}
    if diets:
        parts.append(f"It meets the group's dietary requirement ({', '.join(sorted(diets))}).")

    return " ".join(parts)


def explain_all(result, users, df):
    return {rid: explain(rid, result, users, df) for rid in result.index}
