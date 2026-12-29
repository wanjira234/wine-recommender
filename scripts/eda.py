"""Explore the cleaned reviews. Writes docs/eda.json and the charts in docs/figures.

    python scripts/eda.py path/to/winemag-data-130k-v2.csv      (run evaluate.py first)
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wine_recommender.data import build_catalogue, clean_reviews  # noqa: E402
from wine_recommender.traits import extract_traits  # noqa: E402

FIG = ROOT / "docs/figures"
FIG.mkdir(parents=True, exist_ok=True)
INK, SOFT, GRID, WINE, REST = "#26201f", "#6b6361", "#e7e2e0", "#8c2f4b", "#b9b1ae"
plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT,
                     "ytick.color": INK, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150, "savefig.bbox": "tight"})

raw = pd.read_csv(sys.argv[1], index_col=0)
clean, _ = clean_reviews(raw)
wines, steps = build_catalogue(raw)
lengths = clean["description"].str.split().str.len()
n_traits = clean["description"].map(extract_traits).str.len()


def title(ax, head, sub):
    ax.set_title(head + "\n", loc="left", fontsize=13, fontweight="bold")
    ax.text(0, 1.02, sub, transform=ax.transAxes, color=SOFT, fontsize=10)


# 1. Price against score
by_score = clean.groupby("points")["price"].agg(["median", "size"])
by_score = by_score[by_score["size"] >= 30]
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.plot(by_score.index, by_score["median"], color=WINE, lw=2, marker="o", ms=6)
for p in [80, 90, 95, by_score.index.max()]:
    ax.annotate(f"${by_score.loc[p, 'median']:.0f}", (p, by_score.loc[p, "median"]), xytext=(0, 9) if p == 80 else (-6, 8),
                textcoords="offset points", ha="center" if p == 80 else "right")
ax.set_xticks(range(80, 99, 2))
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True); ax.set_ylim(0)
ax.set_xlabel("Critic's score"); ax.set_ylabel("Middle (median) price, US$")
title(ax, "Price climbs steeply only at the very top scores", "Scores with at least 30 wines")
fig.savefig(FIG / "price_by_score.png"); plt.close(fig)

# 2. Most common traits
counts = wines["traits"].explode().value_counts()
top = (counts.head(20) / len(wines) * 100)[::-1]
fig, ax = plt.subplots(figsize=(8, 6))
ax.barh(top.index, top.values, color=WINE, height=.68)
for y, v in enumerate(top.values):
    ax.text(v + .4, y, f"{v:.0f}%", va="center", color=SOFT, fontsize=10)
ax.xaxis.set_visible(False); ax.spines[["bottom"]].set_visible(False); ax.tick_params(axis="y", length=0)
title(ax, "A few traits turn up everywhere, so they say little on their own", "Share of wines whose review mentions the trait")
fig.savefig(FIG / "common_traits.png"); plt.close(fig)

# 3. Method comparison
res = json.loads((ROOT / "docs/results.json").read_text())["methods"]
names = list(res)[::-1]
vals = [res[m]["same_grape"] * 100 for m in names]
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.barh(names, vals, color=[WINE if "used in the app" in m else REST for m in names], height=.66,
        xerr=[res[m]["same_grape_ci"] * 100 for m in names], error_kw={"ecolor": INK, "lw": 1})
for y, (v, m) in enumerate(zip(vals, names)):
    ax.text(v + res[m]["same_grape_ci"] * 100 + .4, y, f"{v:.0f}%", va="center")
ax.xaxis.set_visible(False); ax.spines[["bottom"]].set_visible(False); ax.tick_params(axis="y", length=0)
title(ax, "Matching on traits finds the same grape far more often than chance",
      "Share of the 10 closest wines made from the same grape. Thin lines: margin of error")
fig.savefig(FIG / "method_comparison.png"); plt.close(fig)

# Traits that set each type of wine apart
share = wines["traits"].explode().to_frame().join(wines["style"]).groupby("style")["traits"].value_counts().unstack(fill_value=0)
share = share.div(wines["style"].value_counts(), axis=0)
overall = counts / len(wines)
distinct = {}
for s in ["Red", "White", "Rosé", "Sparkling", "Dessert & fortified"]:
    lift = (share.loc[s] / overall)[share.loc[s] >= .05].sort_values(ascending=False)
    distinct[s] = [(t, round(float(x), 1)) for t, x in lift.head(6).items()]

facts = {
    "steps": steps, "clean_rows": len(clean), "catalogue_rows": len(wines),
    "missing_raw": raw.isna().mean().round(3).to_dict(),
    "countries": clean["country"].nunique(), "grapes": clean["variety"].nunique(), "wineries": clean["winery"].nunique(),
    "country_share": clean["country"].value_counts(normalize=True).head(6).round(3).to_dict(),
    "kenya_wines": int((clean["country"] == "Kenya").sum()), "south_africa_wines": int((wines["country"] == "South Africa").sum()),
    "points": clean["points"].describe().round(2).to_dict(), "price": clean["price"].describe().round(2).to_dict(),
    "price_points_pearson": float(clean["price"].corr(clean["points"])),
    "price_points_spearman": float(clean["price"].corr(clean["points"], method="spearman")),
    "review_words": lengths.describe().round(1).to_dict(), "traits_per_review": n_traits.describe().round(2).to_dict(),
    "reviews_with_no_trait": float((n_traits == 0).mean()), "tasters": clean["taster_name"].nunique(),
    "style_counts": wines["style"].value_counts().to_dict(), "n_traits": len(counts),
    "commonest": (overall.head(6)).round(3).to_dict(), "rarest": (overall.tail(6)).round(4).to_dict(), "distinctive": distinct,
}
(ROOT / "docs/eda.json").write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n")
print(json.dumps(facts, indent=1, ensure_ascii=False))
