"""Clean the raw Kaggle file into the small catalogue that the app uses."""
import pandas as pd

from .styles import wine_style
from .traits import extract_traits

MIN_TRAITS = 3  # fewer than this and there is too little to compare on


def clean_reviews(raw):
    """Drop repeats and unusable rows. Returns (clean table, rows left after each step)."""
    steps = [("Raw reviews", len(raw))]
    df = raw.drop_duplicates()
    steps.append(("Exact repeat rows removed", len(df)))
    df = df.drop_duplicates("description")
    steps.append(("Same review text under another entry removed", len(df)))
    df = df.dropna(subset=["variety", "country", "price"])
    steps.append(("Missing price, country or grape removed", len(df)))
    # The same wine and year reviewed twice: keep the higher score.
    df = df.sort_values("points", ascending=False, kind="stable").drop_duplicates("title").sort_index()
    steps.append(("Same wine and year reviewed twice: one kept", len(df)))
    return df, steps


def build_catalogue(raw):
    df, steps = clean_reviews(raw)
    df = df.assign(traits=df["description"].map(extract_traits))
    df = df[df["traits"].str.len() >= MIN_TRAITS]
    steps.append((f"Fewer than {MIN_TRAITS} tasting traits removed", len(df)))
    df["style"] = [wine_style(v, t) for v, t in zip(df["variety"], df["title"])]
    return df.reset_index(drop=True), steps


def load_catalogue(path):
    df = pd.read_parquet(path)
    df["traits"] = df["traits"].str.split("|")
    return df
