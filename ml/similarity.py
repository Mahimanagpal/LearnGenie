"""Cosine similarity: cos(A,B) = (A . B) / (||A|| ||B||)."""
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


def similarity_matrix(user_vector, course_matrix) -> np.ndarray:
    """Returns a 1D array of similarity scores, one per course."""
    sims = cosine_similarity(user_vector, course_matrix)
    return sims.flatten()


def top_n_indices(scores: np.ndarray, n: int = 10) -> list:
    """Uses argpartition (heap-like O(n) selection) then sorts the top n."""
    if n >= len(scores):
        order = np.argsort(-scores)
        return order.tolist()
    idx = np.argpartition(-scores, n)[:n]
    idx = idx[np.argsort(-scores[idx])]
    return idx.tolist()
