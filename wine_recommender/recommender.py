"""The recommender itself.

1. Every wine is a list of tasting traits.
2. TF-IDF gives each trait a weight: a trait few wines share (pencil lead) says
   more about a wine than one that many share (cherry).
3. Cosine similarity compares the traits you asked for with every wine: 1 means
   the same mix of traits, 0 means nothing in common.
"""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .traits import ALL_TRAITS


def _as_is(tokens):
    return tokens


class WineRecommender:
    def __init__(self, wines, use_idf=True):
        self.wines = wines.reset_index(drop=True)
        self.vectorizer = TfidfVectorizer(analyzer=_as_is, vocabulary=ALL_TRAITS, use_idf=use_idf)
        self.matrix = self.vectorizer.fit_transform(self.wines["traits"])

    def _rank(self, query, mask, k, one_per_winery):
        scores = (self.matrix @ query.T).toarray().ravel()
        if mask is not None:
            scores = np.where(np.asarray(mask), scores, -1.0)
        # Best match first; the critic's score settles ties, then the wine's position.
        order = np.lexsort((np.arange(len(scores)), -self.wines["points"].to_numpy(), -scores.round(6)))
        picked, seen = [], set()
        wineries = self.wines["winery"].to_numpy()
        for i in order:
            if scores[i] <= 0 or len(picked) == k:
                break
            if one_per_winery:
                if wineries[i] in seen:
                    continue
                seen.add(wineries[i])
            picked.append(i)
        out = self.wines.iloc[picked].copy()
        out["match"] = scores[picked]
        out["because"] = [self._explain(query, i) for i in picked]
        return out

    def _explain(self, query, i):
        """Shared traits with the share of the match each one is responsible for."""
        parts = query.multiply(self.matrix[i]).tocoo()
        total = parts.data.sum()
        pairs = [(ALL_TRAITS[c], float(v / total)) for c, v in zip(parts.col, parts.data)]
        return sorted(pairs, key=lambda p: -p[1])

    def by_traits(self, traits, mask=None, k=10, one_per_winery=True):
        unknown = set(traits) - set(ALL_TRAITS)
        if unknown:
            raise ValueError(f"Unknown traits: {sorted(unknown)}")
        if not traits:
            raise ValueError("Pick at least one trait")
        return self._rank(self.vectorizer.transform([list(traits)]), mask, k, one_per_winery)

    def similar_to(self, index, mask=None, k=10, one_per_winery=True):
        """Wines most like the one at `index`, from other wineries."""
        others = (self.wines["winery"] != self.wines.at[index, "winery"]).to_numpy()
        mask = others if mask is None else others & np.asarray(mask)
        return self._rank(self.matrix[index], mask, k, one_per_winery)
