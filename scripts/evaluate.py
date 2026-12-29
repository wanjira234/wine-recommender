"""Test the recommender against simpler methods. Writes docs/results.json.

    python scripts/evaluate.py path/to/winemag-data-130k-v2.csv

There is no record of what real customers bought or liked, so nobody can measure
"did the customer enjoy it" here. Two stand-in questions are used instead, neither
of which the recommender is told the answer to:

  Same grape      Of the 10 closest wines from other wineries, how many are made
                  from the same grape? (Grape names are never used as traits.)
  Other vintage   A wine reviewed in several years should taste alike each year.
                  Does another year of the same wine appear in the closest 10?
"""
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wine_recommender.data import build_catalogue  # noqa: E402
from wine_recommender.recommender import WineRecommender  # noqa: E402

SEED, N, K = 42, 3000, 10
rng = np.random.default_rng(SEED)
wines, _ = build_catalogue(pd.read_csv(sys.argv[1], index_col=0))
n = len(wines)
grape = wines["variety"].to_numpy()
winery = wines["winery"].to_numpy()
style = wines["style"].to_numpy()
family = wines["title"].str.replace(r"\b(?:19|20)\d\d\b", "", regex=True).str.replace(r"\s+", " ", regex=True).str.strip()
family = (family + "|" + wines["variety"]).to_numpy()
fam_size = pd.Series(family).map(pd.Series(family).value_counts()).to_numpy()
common = pd.Series(grape).map(pd.Series(grape).value_counts()).to_numpy() >= 50

q_grape = rng.choice(np.flatnonzero(common), N, replace=False)
q_vint = rng.choice(np.flatnonzero(fam_size > 1), N, replace=False)

tfidf = WineRecommender(wines).matrix
plain = WineRecommender(wines, use_idf=False).matrix

# Whole-review comparison, with grape, winery and place names blanked out so the
# text cannot simply give the answer away.
giveaway = set()
for col in ["variety", "winery", "province", "country", "region_1", "designation"]:
    for name in wines[col].dropna().unique():
        giveaway |= set(re.findall(r"\w\w+", name.lower()))
keep = {w for ts in wines["traits"] for t in ts for w in re.findall(r"\w\w+", t)}
full = TfidfVectorizer(stop_words=sorted(giveaway - keep), min_df=5, sublinear_tf=True, token_pattern=r"(?u)\b[^\W\d]\w+\b")
fulltext = full.fit_transform(wines["description"])


def closest(matrix, queries, exclude_winery, same_style=False):
    out = []
    for s in range(0, len(queries), 200):
        block = queries[s:s + 200]
        scores = (matrix[block] @ matrix.T).toarray()
        for row, q in zip(scores, block):
            row[q] = -1
            if exclude_winery:
                row[winery == winery[q]] = -1
            if same_style:
                row[style != style[q]] = -1
            # Ties are broken at random so row order in the file cannot help.
            top = np.argpartition(-(row + rng.random(n) * 1e-9), K)[:K]
            out.append(top)
    return np.array(out)


def at_random(queries, exclude_winery, same_style=False):
    out = []
    for q in queries:
        ok = np.ones(n, bool)
        ok[q] = False
        if exclude_winery:
            ok &= winery != winery[q]
        if same_style:
            ok &= style == style[q]
        out.append(rng.choice(np.flatnonzero(ok), K, replace=False))
    return np.array(out)


methods = {
    "Random wines": None,
    "Random wines of the same type (red, white...)": "style",
    "Traits, all weighted equally": plain,
    "Traits with TF-IDF": tfidf,
    "Traits with TF-IDF, same type only (used in the app)": (tfidf,),
    "Whole review text with TF-IDF": fulltext,
}
results, per_query = {}, {}
for name, m in methods.items():
    if m is None or isinstance(m, str):
        a, b = at_random(q_grape, True, m is not None), at_random(q_vint, False, m is not None)
    elif isinstance(m, tuple):
        a, b = closest(m[0], q_grape, True, True), closest(m[0], q_vint, False, True)
    else:
        a, b = closest(m, q_grape, True), closest(m, q_vint, False)
    g = (grape[a] == grape[q_grape][:, None]).mean(axis=1)
    v = (family[b] == family[q_vint][:, None]).any(axis=1).astype(float)
    per_query[name] = (g, v)
    ci = lambda x: float(1.96 * x.std(ddof=1) / np.sqrt(len(x)))
    results[name] = {"same_grape": float(g.mean()), "same_grape_ci": ci(g),
                     "other_vintage": float(v.mean()), "other_vintage_ci": ci(v)}
    print(f"{name:<54} same grape {g.mean():6.1%} ±{ci(g):.1%}   other vintage {v.mean():6.1%} ±{ci(v):.1%}")

a, b = per_query["Traits with TF-IDF"], per_query["Traits, all weighted equally"]
idf = {}
for i, key in enumerate(["same_grape", "other_vintage"]):
    d = a[i] - b[i]
    idf[key] = [float(d.mean()), float(1.96 * d.std(ddof=1) / np.sqrt(len(d)))]
    print(f"TF-IDF minus equal weights, {key}: {d.mean():+.2%} ±{idf[key][1]:.2%}")

# Critics have favourite words. Is the recommender matching the critic, not the taste?
critic = wines["taster_name"].fillna("").to_numpy()
named = q_grape[critic[q_grape] != ""]
near, rand = closest(tfidf, named, True, True), at_random(named, True, True)
same_critic = [float((critic[x] == critic[named][:, None]).mean()) for x in (near, rand)]


def other_critic_only(use_model):
    hits = []
    for s in range(0, len(named), 200):
        block = named[s:s + 200]
        scores = (tfidf[block] @ tfidf.T).toarray() if use_model else rng.random((len(block), n))
        for row, q in zip(scores, block):
            ok = (critic != critic[q]) & (critic != "") & (winery != winery[q]) & (style == style[q])
            row = np.where(ok, row + rng.random(n) * 1e-9, -1)
            hits.append((grape[np.argpartition(-row, K)[:K]] == grape[q]).mean())
    return float(np.mean(hits))


critic_check = {"same_critic_app": same_critic[0], "same_critic_random": same_critic[1],
                "same_grape_other_critics_app": other_critic_only(True),
                "same_grape_other_critics_random": other_critic_only(False)}
print(critic_check)

# How well do the results contain what was asked for, and how fast?
rec = WineRecommender(wines)
got, times = [], []
for i in rng.choice(n, 500, replace=False):
    ask = list(rng.choice(wines["traits"][i], 3, replace=False))
    t = time.perf_counter()
    res = rec.by_traits(ask)
    times.append(time.perf_counter() - t)
    got.append(np.mean([len(set(ask) & set(x)) / 3 for x in res["traits"]]))
speed = {"median_ms": float(np.median(times) * 1000), "p95_ms": float(np.percentile(times, 95) * 1000)}
print(f"Requested traits present in results: {np.mean(got):.1%}; {speed}")

(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/results.json").write_text(json.dumps({
    "wines": n, "queries": N, "k": K, "seed": SEED, "methods": results,
    "tfidf_minus_equal": idf, "critic_check": critic_check, "requested_traits_present": float(np.mean(got)), "speed": speed,
}, indent=2) + "\n")
