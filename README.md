# Wine recommender

Say what you like the taste of, and get matching wines from 92,839 reviewed by professional critics, with the reason for every match.

![The app showing wines that match cherry, plum and vanilla](docs/figures/app.png)

## What it does

- **Choose by taste:** pick tastes, a budget and a lowest critic's score.
- **More like a wine I know:** name a wine and get the closest ones from other wineries.
- **Taste guide:** see which grapes a tasting word usually points to.

## How it works

Each review is searched for 80 tasting traits. **TF-IDF** makes rare traits count for more than common ones, and **cosine similarity** measures how close two wines are.

## Does it work?

| Of the 10 closest wines, how many share the grape? | |
|---|---:|
| Random wines of the same type | 12.1% |
| **This recommender** (never told the grape) | **25.9%** |

Part of that comes from critics having favourite words. Counting only wines by other critics, it is 16.3% against 10.6%. No customer ratings were available, so whether people *enjoy* the matches is untested.

The [research write-up](docs/RESEARCH.md) covers the problem, earlier studies, data, method, tests and limits.

## Run it

Needs Python 3.10 or newer.

```bash
git clone https://github.com/wanjira234/wine-recommender
cd wine-recommender
pip install -r requirements.txt
streamlit run app.py
```

To run the tests: `pip install -r requirements-dev.txt`, then `python -m pytest`.

To rebuild everything, download `winemag-data-130k-v2.csv` from [Kaggle](https://www.kaggle.com/datasets/zynicide/wine-reviews), then:

```bash
python scripts/build_data.py path/to/winemag-data-130k-v2.csv   # the app's wine list
python scripts/evaluate.py path/to/winemag-data-130k-v2.csv     # the tests above
python scripts/eda.py path/to/winemag-data-130k-v2.csv          # the charts
```

## What's where

| | |
|---|---|
| `app.py` | The app |
| `wine_recommender/` | Trait finding, cleaning and the recommender |
| `scripts/` | Rebuild the data, tests and charts |
| `docs/` | Write-up and measured results |
| `data/wines.parquet` | Cleaned wine list, without the review text |

## Credits

Built by Epiphany Wanjira Kiruri, from her BSc IT research project at JKUAT.

- Data: [Wine Reviews](https://www.kaggle.com/datasets/zynicide/wine-reviews) by Zack Thoutt, from Wine Enthusiast. `data/wines.parquet` is adapted from it and shared under the same [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) licence: credit it, no commercial use.
- The student version used [Lee Wan Xian's Wine Recommender capstone](https://github.com/leewanxian/wine_recommender) as a starting point. This version was written fresh.
