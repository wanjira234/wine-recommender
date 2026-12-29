from pathlib import Path

import pandas as pd
import pytest

from wine_recommender.data import clean_reviews, load_catalogue
from wine_recommender.recommender import WineRecommender
from wine_recommender.styles import wine_style
from wine_recommender.traits import extract_traits

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("text, expected", [
    ("Ripe blackberries and VANILLA.", ["blackberry", "vanilla"]),
    ("Black cherry fruit", ["black cherry", "cherry"]),
    ("A full-bodied red", ["full-bodied"]),
    ("There is no oak here, just lemon", ["lemon"]),
    ("Not too smoky; plum", ["plum"]),
    ("Pineapple notes", ["pineapple"]),  # must not count as apple
    ("Rosé style", []),                   # must not count as rose petals
    ("", []),
])
def test_extract_traits(text, expected):
    assert extract_traits(text) == expected


@pytest.mark.parametrize("variety, title, style", [
    ("Pinot Noir", "", "Red"), ("Chardonnay", "", "White"), ("Garnacha Blanca", "", "White"),
    ("Rosé", "", "Rosé"), ("Champagne Blend", "Brut", "Sparkling"), ("Port", "", "Dessert & fortified"),
    ("Bordeaux-style White Blend", "", "White"), ("Gewürztraminer", "", "White"), ("Pinot Nero", "", "Red"),
    ("Something Unheard Of", "", "Unknown"),
])
def test_wine_style(variety, title, style):
    assert wine_style(variety, title) == style


def test_cleaning_removes_repeats_and_missing_prices():
    row = dict(description="a", variety="v", country="c", price=10.0, points=90, title="t1")
    raw = pd.DataFrame([row, row, {**row, "description": "b", "price": None, "title": "t2"},
                        {**row, "description": "c", "points": 95}])
    clean, _ = clean_reviews(raw)
    assert clean["points"].tolist() == [95]


@pytest.fixture
def small():
    return WineRecommender(pd.DataFrame({
        "title": list("ABCD"), "winery": ["w1", "w1", "w2", "w3"], "points": [90, 95, 92, 91],
        "traits": [["cherry", "vanilla", "smooth"], ["cherry", "vanilla", "smooth"],
                   ["cherry", "earthy", "leather"], ["lemon", "crisp", "mineral"]],
    }))


def test_best_match_first_and_ties_go_to_higher_score(small):
    out = small.by_traits(["cherry", "vanilla", "smooth"], one_per_winery=False)
    assert out["title"].tolist() == ["B", "A", "C"]
    assert out["match"].iloc[0] == pytest.approx(1)


def test_one_per_winery_and_filter(small):
    out = small.by_traits(["cherry"])
    assert sorted(out["title"]) == ["B", "C"]  # A and B share a winery; B scores higher
    only = small.by_traits(["cherry"], mask=[False, False, True, True])
    assert only["title"].tolist() == ["C"]


def test_reasons_add_up_to_the_match(small):
    for reasons in small.by_traits(["cherry", "vanilla"])["because"]:
        assert sum(share for _, share in reasons) == pytest.approx(1)
        assert {t for t, _ in reasons} <= {"cherry", "vanilla"}


def test_similar_leaves_out_same_winery(small):
    assert "w1" not in small.similar_to(0)["winery"].tolist()


def test_bad_input(small):
    with pytest.raises(ValueError):
        small.by_traits(["petrol station"])
    with pytest.raises(ValueError):
        small.by_traits([])


def test_real_catalogue():
    wines = load_catalogue(ROOT / "data/wines.parquet")
    assert wines["title"].is_unique and wines["price"].notna().all()
    assert "description" not in wines  # review text is not ours to republish
    out = WineRecommender(wines).by_traits(["cherry", "vanilla", "smooth"], wines["price"] <= 20)
    assert len(out) == 10 and (out["price"] <= 20).all() and out["winery"].is_unique
