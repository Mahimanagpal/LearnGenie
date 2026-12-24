"""TF-IDF vectorization wrapper used by the recommender.

Matches the synopsis's requirement of Content-Based Filtering using
TF-IDF(t,d) = TF(t,d) * IDF(t), IDF(t) = log(N / DF(t)).
scikit-learn's TfidfVectorizer implements this (with smoothing) efficiently.
"""
from sklearn.feature_extraction.text import TfidfVectorizer

try:
    from ml.preprocessing import clean_text
except ImportError:
    # Running this file directly (e.g. `python tfidf_model.py` from inside
    # ml/) rather than as part of the `ml` package - fall back to a sibling
    # import instead of requiring PYTHONPATH to be set.
    from preprocessing import clean_text


class TfidfModel:
    def __init__(self, max_features: int = 5000, ngram_range=(1, 2)):
        self.vectorizer = TfidfVectorizer(
            max_features=max_features,
            ngram_range=ngram_range,
            preprocessor=clean_text,
        )
        self._fitted = False

    def fit(self, documents: list):
        """Fit on the full corpus (all course documents)."""
        self.vectorizer.fit(documents)
        self._fitted = True
        return self

    def transform(self, documents: list):
        if not self._fitted:
            raise RuntimeError("TfidfModel must be fit() before transform()")
        return self.vectorizer.transform(documents)

    def fit_transform(self, documents: list):
        self._fitted = True
        return self.vectorizer.fit_transform(documents)

    def vocabulary_size(self) -> int:
        return len(self.vectorizer.vocabulary_) if self._fitted else 0


if __name__ == "__main__":
    # Quick standalone smoke test: `python tfidf_model.py` from inside ml/.
    docs = ["python programming basics", "javascript web development", "python data science"]
    tfidf = TfidfModel()
    matrix = tfidf.fit_transform(docs)
    print(f"Fitted on {matrix.shape[0]} documents, vocabulary size: {tfidf.vocabulary_size()}")
    print("TF-IDF module working correctly.")
