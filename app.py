"""HITHarmony Streamlit frontend.

1. Start the API (project root):      uvicorn BACKEND.main:app --reload
2. Start this app (project root):     streamlit run FRONTEND/app.py
"""
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="HITHarmony", page_icon="🍽️", layout="wide")

DEFAULT_API = "http://127.0.0.1:8000"
METHODS = {
    "average": "Average (balanced)",
    "least_misery": "Least Misery (nobody unhappy)",
    "most_pleasure": "Most Pleasure (best for someone)",
    "borda": "Borda (rank-based)",
}
PRICE_NAMES = {1: "Budget", 2: "Mid-range", 3: "Premium", 4: "Luxury"}


# ---------------------------------------------------------------- API helpers
def base_url():
    return st.session_state.get("api_url", DEFAULT_API).rstrip("/")


def call_api(method, path, **kwargs):
    """Call the backend. Returns parsed JSON, or None after showing an error."""
    try:
        resp = requests.request(method, base_url() + path, timeout=30, **kwargs)
    except requests.exceptions.RequestException:
        st.error(f"Cannot reach the API at {base_url()}. Start it from the project root with:\n\n"
                 "`uvicorn BACKEND.main:app --reload`")
        return None
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("detail", resp.text)
        except ValueError:
            detail = resp.text
        if isinstance(detail, list):
            detail = "; ".join(d.get("msg", str(d)) for d in detail)
        st.error(f"API error {resp.status_code}: {detail}")
        return None
    return resp.json() if resp.content else {}


@st.cache_data(ttl=300, show_spinner=False)
def load_options(url):
    r = requests.get(url + "/options", timeout=15)
    r.raise_for_status()
    return r.json()


def price_label(level):
    return "No limit" if level is None else f"{level} – {PRICE_NAMES.get(level, 'Level ' + str(level))}"


def any_label(value):
    return "Any" if value is None else value.title()


# ---------------------------------------------------------------- group form
def collect_users(options, count):
    users = []
    for i in range(count):
        with st.expander(f"👤 Member {i + 1}", expanded=count <= 4):
            c1, c2, c3 = st.columns(3)
            name = c1.text_input("Name", value=f"Member {i + 1}", key=f"name_{i}").strip()
            diet = c2.selectbox("Diet", options["diets"], format_func=str.title, key=f"diet_{i}")
            budget = c3.selectbox("Maximum budget", [None] + options["price_levels"],
                                  format_func=price_label, key=f"budget_{i}")
            cuisines = st.multiselect("Preferred cuisines", options["cuisines"],
                                      format_func=str.title, key=f"cuisines_{i}")
            c4, c5, c6 = st.columns(3)
            min_rating = c4.slider("Minimum rating (0 = any)", 0.0, 5.0, 0.0, 0.5, key=f"rating_{i}")
            ambience = c5.selectbox("Ambience", [None] + options["ambience"],
                                    format_func=any_label, key=f"amb_{i}")
            meal = c6.selectbox("Meal type", [None] + options["meal_types"],
                                format_func=any_label, key=f"meal_{i}")

        user = {"name": name, "cuisines": cuisines, "diet": diet}
        if budget is not None:
            user["budget"] = budget
        if min_rating > 0:
            user["min_rating"] = min_rating
        if ambience:
            user["ambience"] = ambience
        if meal:
            user["meal_type"] = meal
        users.append(user)
    return users


def users_problem(users):
    names = [u["name"] for u in users]
    if "" in names:
        return "Every member needs a name."
    if len(set(names)) != len(names):
        return "Member names must be different from each other."
    return None


# ---------------------------------------------------------------- results
def show_results(resp):
    for note in resp["notes"]:
        st.info(note)
    recs = resp["recommendations"]
    if not recs:
        st.warning("No restaurant satisfies all the hard rules for this group "
                   "(for example a diet requirement). Try relaxing one.")
        return

    top = recs[0]
    st.success(f"🏆 Best match for the group: **{top['name']}** "
               f"({top['cuisine'].title()}, rating {top['rating']:.1f})")

    for r in recs:
        title = f"#{r['rank']} · {r['name']} · {r['cuisine'].title()}"
        with st.expander(title, expanded=r["rank"] == 1):
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Final score", f"{r['final_score']:.2f}")
            c2.metric("Group score", f"{r['group_score']:.2f}")
            c3.metric("Fairness", f"{r['fairness']:.2f}")
            c4.metric("Rating", f"{r['rating']:.1f} ⭐")
            st.caption(f"Price: {price_label(r['price_level'])}"
                       + (f" · Area: {r['location'].title()}" if r["location"] else ""))
            st.markdown("**How happy is each member?** (score out of 5)")
            st.bar_chart(pd.DataFrame({"Score": r["user_scores"]}))
            st.markdown(f"**Why this restaurant?** {r['explanation']}")

    points = pd.DataFrame([{"lat": r["lat"], "lon": r["lon"]} for r in recs
                           if r["lat"] is not None and r["lon"] is not None])
    if not points.empty:
        st.markdown("**Where they are**")
        st.map(points)


# ---------------------------------------------------------------- page
st.title("🍽️ HITHarmony")
st.caption("Group restaurant recommendations that balance everyone's preferences and fairness.")

with st.sidebar:
    st.header("Settings")
    st.text_input("API address", value=DEFAULT_API, key="api_url")
    method = st.selectbox("Group method", list(METHODS), format_func=METHODS.get)
    alpha = st.slider("Fairness balance (α)", 0.0, 1.0, 0.6, 0.05,
                      help="1.0 ignores fairness. Lower values penalise unequal satisfaction more.")
    top_k = st.slider("Number of recommendations", 1, 10, 5)

try:
    options = load_options(base_url())
except requests.exceptions.RequestException:
    st.error(f"Cannot reach the API at {base_url()}. Start it from the project root with:\n\n"
             "`uvicorn BACKEND.main:app --reload`")
    st.stop()

st.subheader("1. Who is eating?")
count = st.number_input("Number of members", min_value=2, max_value=10, value=3, step=1)
users = collect_users(options, int(count))
problem = users_problem(users)
if problem:
    st.warning(problem)

tab_rec, tab_cmp, tab_groups = st.tabs(["⭐ Recommend", "⚖️ Compare methods", "💾 Saved groups"])

with tab_rec:
    if st.button("Get recommendations", type="primary", disabled=bool(problem)):
        with st.spinner("Finding the best match..."):
            st.session_state["last"] = call_api(
                "POST", "/recommend",
                json={"users": users, "method": method, "alpha": alpha, "top_k": top_k})
    if st.session_state.get("last"):
        show_results(st.session_state["last"])

with tab_cmp:
    st.write("See how the four group methods choose differently for the same group.")
    if st.button("Compare all methods", disabled=bool(problem)):
        columns = {}
        for key, label in METHODS.items():
            resp = call_api("POST", "/recommend",
                            json={"users": users, "method": key, "alpha": alpha, "top_k": top_k})
            if resp is None:
                break
            columns[label.split(" (")[0]] = [r["name"] for r in resp["recommendations"]]
        if columns:
            table = pd.DataFrame({k: pd.Series(v) for k, v in columns.items()})
            table.index = [f"Rank {i + 1}" for i in range(len(table))]
            st.dataframe(table)

with tab_groups:
    st.markdown("**Save the group above**")
    c1, c2 = st.columns([3, 1])
    group_name = c1.text_input("Group name", placeholder="e.g. Friday dinner", label_visibility="collapsed")
    if c2.button("Save group", disabled=bool(problem) or not group_name.strip()):
        if call_api("POST", "/groups", json={"name": group_name.strip(), "users": users}) is not None:
            st.success("Group saved.")

    st.divider()
    st.markdown("**Saved groups**")
    groups = call_api("GET", "/groups") or []
    if not groups:
        st.caption("No saved groups yet.")
    else:
        chosen = st.selectbox("Choose a group", groups,
                              format_func=lambda g: f"#{g['id']} · {g['name']} ({g['size']} members)")
        st.dataframe(pd.DataFrame(chosen["users"]).fillna(""))
        b1, b2, b3 = st.columns(3)
        if b1.button("Recommend for this group"):
            resp = call_api("POST", f"/groups/{chosen['id']}/recommend",
                            json={"method": method, "alpha": alpha, "top_k": top_k})
            if resp:
                show_results(resp)
        if b2.button("Show history"):
            history = call_api("GET", f"/groups/{chosen['id']}/history") or []
            if not history:
                st.caption("No recommendations yet for this group.")
            for h in history:
                best = h["result"]["recommendations"][0]["name"] if h["result"]["recommendations"] else "none"
                st.write(f"{h['created_at']} · {METHODS.get(h['method'], h['method'])} · top pick: **{best}**")
        if b3.button("Delete group"):
            call_api("DELETE", f"/groups/{chosen['id']}")
            st.rerun()