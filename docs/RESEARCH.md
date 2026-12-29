# Research write-up: recommending wine by taste

Epiphany Wanjira Kiruri

## 1. The problem

A wine shop may stock hundreds of bottles, and the labels mostly name places and grapes. Someone who only knows that they like "smooth, with cherry and vanilla" has no way to turn that into a choice. Connoisseurs have the matching problem: they know one bottle they love and want something close to it.

This project asks: **can the words in professional reviews be used to match people with wines by taste, and can we show that the matches mean something?**

It rebuilds my BSc Information Technology research project at JKUAT, a wine recommendation and management system for The Wine Shop Kenya. That was a full online shop. This version concentrates on the recommender and tests it properly.

## 2. The proposed solution

An app that does two things:

- **Choose by taste.** Pick tastes such as *cherry* or *smoky*, a budget and a lowest critic's score, and get the closest wines.
- **More like a wine I know.** Name a wine and get the closest ones from other wineries.

Each result shows which tastes it matched on, so nobody has to take the recommendation on trust.

## 3. Why this approach

There are two main ways to recommend things.

| | How it works | What it needs |
|---|---|---|
| Collaborative filtering | "People like you bought this" | Many customers, each with a history |
| Content-based filtering | "This tastes like what you asked for" | A description of each item |

The data here has reviews by 19 named critics and no customers at all. Critics are not shoppers: they score what they are assigned. Treating them as customers would give numbers, but not evidence about customers. Content-based filtering fits the data that exists, works for a first-time visitor, and can explain itself.

## 4. What others have done

- **Do reviews carry real information?** Croijmans and colleagues (2020) trained a program on wine reviews from some authors and tested it on an author it had not seen. It predicted colour and grape with high accuracy. So review language is consistent enough to build on.
- **Is TF-IDF good enough?** Yang and colleagues (2022) compared ways of turning reviews into numbers to predict high scores. TF-IDF did well, as did the more complex Doc2Vec, and text beat numeric facts such as price.
- **The closest earlier study.** Wolf (2021) used TF-IDF and cosine similarity on the same Kaggle reviews. The matches looked sensible, but they were judged by eye, and most came from the same critic, because each critic has favourite words.
- **A South African system.** Redelinghuys (2022) had 92,514 real users from Vivino. Collaborative filtering made the best recommendation lists, while content-based methods were best for *explaining* a recommendation.
- **Grouping instead of ranking.** Mahdavian (2018) grouped wines by TF-IDF review text and recommended good-value wines from the groups a person liked.

**The gap this project works on:** earlier content-based work on these reviews was mostly judged by eye. Here the method is measured against simpler ones, and Wolf's same-critic problem is tested directly.

## 5. The data

[Wine Reviews](https://www.kaggle.com/datasets/zynicide/wine-reviews) by Zack Thoutt on Kaggle: 129,971 reviews collected from Wine Enthusiast magazine in 2017, each with a tasting note, score, price, grape, winery and place.

### Cleaning

| Step | Rows left |
|---|---:|
| Raw reviews | 129,971 |
| Remove exact repeat rows | 119,988 |
| Remove the same review text under another entry | 119,955 |
| Remove rows with no price, country or grape | 111,511 |
| Same wine and year reviewed twice: keep the higher score | 110,556 |
| Remove wines with fewer than 3 tasting traits | 92,839 |

The repeats matter. If left in, the app would recommend the same bottle twice.

### What the data looks like

The first three points use the 110,556 cleaned reviews, the rest the 92,839 wines in the app.

- **Scores** run from 80 to 100, with an average of 88.4. Nothing below 80 is included, so this is not a picture of all wine.
- **Prices** run from US$4 to US$3,300. The middle price is US$25.
- **Price and score rise together** (rank correlation 0.61), but the steep part is at the very top.
- **Most wines are from the US** (45% of cleaned reviews). There are no Kenyan wines. South Africa has 1,137 in the app.
- **Types** were worked out from the grape name: 55,762 red, 29,403 white, 3,481 sparkling, 2,715 rosé, 968 dessert or fortified, and 510 that could not be placed.

![Price against score](figures/price_by_score.png)

### Pitfalls found before building

1. **Common words say little.** Cherry appears in 28% of wines, passion fruit in 0.6%. They should not count the same.
2. **Words hide inside words.** "Pineapple" contains "apple", and "black cherry" is more than "cherry".
3. **"No oak" is not oak.** Simple word counting gets this backwards.
4. **Reviews name the grape.** Comparing whole reviews would partly match on "Pinot Noir" and not on taste.
5. **Critics have favourite words** (section 7).

![Most common traits](figures/common_traits.png)

The traits behave as a wine drinker would expect. Compared with all wines, strawberry is 7.3 times as common in rosés, honey 8 times as common in dessert wines and pineapple 3 times as common in whites.

## 6. Method

1. **Find the traits.** Each review is searched for 80 tasting traits in 8 families. The list was written for this project after looking at the most frequent words and word pairs. Different wordings are joined ("cassis" and "black currant"), longer names win over shorter ones, and phrases such as "no oak" are skipped.
2. **Weigh them with TF-IDF.** A trait that few wines have counts for more than one that many share.
3. **Compare with cosine similarity.** 100% means the same mix of traits, 0% means nothing shared. The critic's score only settles ties.
4. **Put full matches first.** Cosine similarity can rank a short review with two of your three tastes above a longer review with all three. The app therefore lists wines that have everything you asked for first.

## 7. Does it work?

There is no record of what customers bought or enjoyed, so enjoyment cannot be measured here. Two stand-in questions were used, on 3,000 randomly chosen wines each. The recommender is not told the answer to either.

- **Same grape:** of the 10 closest wines *from other wineries*, how many are the same grape?
- **Other vintage:** does another year of the same wine appear in the closest 10?

| Method | Same grape | Other vintage |
|---|---:|---:|
| Random wines | 4.6% | 0.03% |
| Random wines of the same type | 12.1% | 0.03% |
| Traits, all weighted equally | 20.9% | 0.9% |
| Traits with TF-IDF | 21.8% | 1.1% |
| **Traits with TF-IDF, same type only (the app's default)** | **25.9%** | **1.3%** |
| Whole review text with TF-IDF | 20.1% | 1.5% |

![Method comparison](figures/method_comparison.png)

**What this shows**

- Matching on traits works: 25.9% against 12.1% for random wines of the same type.
- **TF-IDF helps only a little.** It adds 0.9 percentage points over equal weights (margin of error ±0.4) on grape, and no clear gain on vintage. Most of the benefit comes from the choice of traits.
- 80 traits do about as well as the whole review text, and unlike whole text they can be shown to a customer as a reason.
- **Finding another vintage is hard.** 1.3% is far above chance but low in plain terms. Reviews of the same wine differ from year to year, and there are 92,839 wines to choose from.

### Is it matching the taste or the critic?

Partly the critic. In the app's default setting, **37% of the closest matches come from the same critic, against 9% by chance**. Some of that is natural, since critics tend to cover certain regions and so certain grapes.

As a stricter test, only wines by *other* critics were allowed. Same-grape matches were then 16.3%, against 10.6% by chance. The recommender still finds a real signal, but a smaller one than the headline number suggests.

### Speed

A search of all 92,839 wines takes about 0.02 seconds. My original project required under 2 seconds.

## 8. Limits

- **No real customers.** Sharing a grape is a stand-in for tasting alike, not proof that someone will enjoy the wine.
- **Critic bias**, as measured above.
- **A trait is present or absent.** "A hint of oak" and "massive oak" count the same.
- **Hand-written vocabulary.** The 80 traits were chosen while looking at this same data.
- **Old prices.** They are US dollar prices from 2017 or earlier, not Kenyan shelf prices.
- **Not the shop's stock.** The wines are Wine Enthusiast's, not The Wine Shop Kenya's.

## 9. What comes next

1. Test with real people: show each person the app's picks mixed with random ones and ask which they prefer, without saying which is which.
2. Correct for each critic's favourite words.
3. Load a Kenyan shop's own stock and prices.
4. Add food pairing, which needs a new data source.
5. Add collaborative filtering once there are customers with a purchase history.

## Credits

- **Data:** Zack Thoutt, *Wine Reviews*, Kaggle, from Wine Enthusiast. Shared under CC BY-NC-SA 4.0.
- **Earlier work:** the student version of this project used [Lee Wan Xian's Wine Recommender capstone](https://github.com/leewanxian/wine_recommender) as a starting point, including its data analysis and KNN experiments. This version has new code, its own trait list and its own measurements.

## References

- Croijmans, I., Hendrickx, I., Lefever, E., Majid, A., & van den Bosch, A. (2020). [Uncovering the language of wine experts](https://doi.org/10.1017/S1351324919000500). *Natural Language Engineering*, 26, 511–530.
- Mahdavian, R. (2018). [Grapevine: A wine prediction algorithm using multi-dimensional clustering methods](https://arxiv.org/abs/1807.00692). arXiv:1807.00692.
- Redelinghuys, J. (2022). [soMLier: A South African wine recommender system](https://open.uct.ac.za/bitstreams/870549ad-1f65-434e-b87d-e19272caf564/download). Master's dissertation, University of Cape Town.
- Wolf, G. (2021). [Detecting wine taste using recommender systems](https://essay.utwente.nl/fileshare/file/86844/Wolf_BA_EEMCS.pdf). Bachelor's thesis, University of Twente.
- Yang, C., Barth, J., Katumullage, D., & Cao, J. (2022). [Wine review descriptors as quality predictors: Evidence from language processing techniques](https://www.cambridge.org/core/product/7D79E9E59F161C8E7E8582A8187837D2/core-reader). *Journal of Wine Economics*, 17(1), 64–80.
