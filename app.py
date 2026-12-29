"""Wine recommender app. Run with: streamlit run app.py"""
import json
import unicodedata
from pathlib import Path

import streamlit as st

from wine_recommender.data import load_catalogue
from wine_recommender.recommender import WineRecommender
from wine_recommender.styles import STYLES
from wine_recommender.traits import ALL_TRAITS, TRAITS

ROOT = Path(__file__).parent
BUDGETS = [10, 15, 20, 30, 50, 75, 100, 200, "Any"]

st.set_page_config(page_title="Wine recommender", page_icon="🍷", layout="wide")


@st.cache_resource(show_spinner="Opening the cellar...")
def get_recommender():
    return WineRecommender(load_catalogue(ROOT / "data/wines.parquet"))


def plain(text):
    """Lower case without accents, so "chateau" finds "Château"."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


@st.cache_data
def search_titles():
    return get_recommender().wines["title"].map(plain)


def md(text):
    """Stop $ and other symbols in wine names being read as formatting."""
    for ch in "\\$*_[]`~#":
        text = text.replace(ch, "\\" + ch)
    return text


def filters(key, wines, styles=True):
    """Draw the filter controls. Returns which wines pass."""
    ok = wines["price"].notna()
    if styles:
        chosen = st.pills("Type of wine", STYLES, selection_mode="multi", key=f"{key}_style",
                          help="Leave empty for any type")
        if chosen:
            ok &= wines["style"].isin(chosen)
    budget = st.select_slider("Most you want to pay (US$)", BUDGETS, value=50, key=f"{key}_budget")
    if budget != "Any":
        ok &= wines["price"] <= budget
    points = st.slider("Lowest critic's score", 80, 95, 88, key=f"{key}_points",
                       help="Critics here score from 80 to 100")
    ok &= wines["points"] >= points
    countries = st.multiselect("Country", sorted(wines["country"].unique()), key=f"{key}_country",
                               placeholder="Any country")
    if countries:
        ok &= wines["country"].isin(countries)
    return ok


def show(results, asked=None):
    if results.empty:
        st.info("No wine fits all of that. Try a higher budget, a lower score or fewer filters.")
        return
    for w in results.itertuples():
        with st.container(border=True):
            left, right = st.columns([5, 1])
            left.markdown(f"**{md(w.title)}**")
            left.caption(md(f"{w.variety} · {w.province}, {w.country} · {w.points} points · US${w.price:.0f}"))
            right.metric("Match", f"{w.match:.0%}")
            shared = [t for t, _ in w.because]
            line = "**Matches on:** " + " ".join(f":primary-badge[{t}]" for t in shared)
            extra = [t for t in w.traits if t not in shared]
            if extra:
                line += "  \n**Also tastes of:** " + ", ".join(extra)
            st.markdown(line)
            if asked:
                missing = [t for t in asked if t not in shared]
                if missing:
                    st.caption("Not mentioned in its review: " + ", ".join(missing))


rec = get_recommender()
wines = rec.wines

st.title("Find a wine you'll like")
st.write(f"Say what you like the taste of, and get matches from {len(wines):,} wines reviewed by professional critics.")

tab_taste, tab_like, tab_guide, tab_how = st.tabs(
    ["Choose by taste", "More like a wine I know", "Taste guide", "How it works"])

with tab_taste:
    side, main = st.columns([2, 3], gap="large")
    with side:
        st.subheader("What do you like?")
        asked = []
        for i, (family, traits) in enumerate(TRAITS.items()):
            with st.expander(family, expanded=i == 0):
                asked += st.pills(family, list(traits), selection_mode="multi", key=f"t_{i}",
                                  label_visibility="collapsed") or []
        st.subheader("Narrow it down")
        mask = filters("taste", wines)
    with main:
        if not asked:
            st.info("Pick a few tastes to start. Two to five works best. "
                    "Not sure? Try **cherry**, **vanilla** and **smooth**.")
        else:
            # Cosine similarity alone can rank a short review with two of your three
            # tastes above a longer one with all three, so full matches go first.
            has_all = wines["traits"].map(set(asked).issubset)
            full = rec.by_traits(asked, mask & has_all)
            close = rec.by_traits(asked, mask & ~has_all & ~wines["winery"].isin(full["winery"]), k=10 - len(full))
            if len(full):
                st.subheader("Has everything you asked for")
                show(full)
            if len(close):
                st.subheader("Close, but missing something")
                show(close, asked)
            if full.empty and close.empty:
                show(full)

with tab_like:
    side, main = st.columns([2, 3], gap="large")
    with side:
        text = st.text_input("Name of a wine you enjoyed", placeholder="e.g. Kanonkop Pinotage")
        pick = None
        if text.strip():
            hits = search_titles()
            found = wines["price"].notna()
            for word in plain(text).split():
                found &= hits.str.contains(word, regex=False)
            options = wines.index[found][:50].tolist()
            if options:
                pick = st.selectbox("Which one?", options, format_func=lambda i: wines.at[i, "title"])
            else:
                st.info("Not in this collection. Try just the winery or the grape.")
        same_type = st.toggle("Same type of wine only", value=True)
        mask = filters("like", wines, styles=False)
    with main:
        if pick is not None:
            w = wines.loc[pick]
            st.markdown(f"**{md(w['title'])}** tastes of: " + ", ".join(w["traits"]))
            if same_type:
                mask = mask & (wines["style"] == w["style"])
            st.subheader("Wines like it")
            show(rec.similar_to(pick, mask))
        else:
            st.info("Type the name of a wine and the closest ones from other wineries appear here.")

with tab_guide:
    st.write("Wondering what a tasting word points to? Pick one to see where it turns up most.")
    trait = st.selectbox("Tasting word", sorted(ALL_TRAITS), index=sorted(ALL_TRAITS).index("cherry"))
    has = wines["traits"].map(lambda t: trait in t)
    usual = has.mean()
    sizes = wines["variety"].value_counts()
    big = sizes[sizes >= 200].index
    by_grape = has[wines["variety"].isin(big)].groupby(wines["variety"].astype(str)).mean().sort_values(ascending=False).head(8)
    st.markdown(f"Critics mention **{trait}** in {usual:.1%} of these wines. It shows up most often in:")
    st.dataframe(
        {"Grape or blend": by_grape.index, "Mention it": (by_grape * 100).to_numpy()},
        hide_index=True, width=640,
        column_config={"Mention it": st.column_config.ProgressColumn(
            "Share of its wines", format="%.0f%%", min_value=0, max_value=100)},
    )

with tab_how:
    results = json.loads((ROOT / "docs/results.json").read_text())
    app, chance = (results["methods"][m]["same_grape"] for m in
                   ["Traits with TF-IDF, same type only (used in the app)", "Random wines of the same type (red, white...)"])
    st.markdown(f"""
**1. Read the reviews.** Each critic's review is searched for {len(ALL_TRAITS)} tasting words, such as *cherry*, *smoky* or *crisp*.

**2. Weigh the words.** Many wines taste of cherry, so that says little. Few taste of pencil lead, so that says a lot.
Rarer words count for more. This is called **TF-IDF**.

**3. Compare.** Your choices are compared with every wine. 100% means exactly the same mix of tastes, 0% means nothing in
common. This is called **cosine similarity**.

**Does it work?** Given a wine, {app:.0%} of the 10 closest matches are made from the same grape, though the recommender is
never told the grape. Picking wines of the same type at random gets {chance:.0%}.

**What it can't tell you.** No customer ratings were available, so it is not proven that people enjoy the matches.
Reviews and US dollar prices date from 2017 or earlier.
""")
    st.caption("Data: Wine Reviews by Zack Thoutt on Kaggle, from Wine Enthusiast (CC BY-NC-SA 4.0). "
               "A student portfolio project, not a shop. For adults of legal drinking age.")
