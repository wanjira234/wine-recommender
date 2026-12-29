"""Build data/wines.parquet from the Kaggle file.

    python scripts/build_data.py path/to/winemag-data-130k-v2.csv
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wine_recommender.data import build_catalogue  # noqa: E402

raw = pd.read_csv(sys.argv[1], index_col=0)
wines, steps = build_catalogue(raw)
out = wines[["title", "winery", "variety", "style", "country", "province", "points", "price"]].copy()
out["traits"] = wines["traits"].str.join("|")
out["points"] = out["points"].astype("int16")
out["price"] = out["price"].astype("float32")
for c in ["variety", "style", "country", "province"]:
    out[c] = out[c].astype("category")
out.to_parquet(ROOT / "data/wines.parquet", index=False, compression="zstd")
(ROOT / "data/build_steps.json").write_text(json.dumps(steps, indent=2) + "\n")
for name, n in steps:
    print(f"{n:>8,}  {name}")
print(out["style"].value_counts().to_string())
