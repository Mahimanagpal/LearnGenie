"""Recommendation evaluation metrics.

Run against a manually labelled test set: for each test user, a list of
recommended course ids (ranked) and a set of course ids known to be relevant.
"""


def precision_at_k(recommended: list, relevant: set, k: int) -> float:
    top_k = recommended[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for c in top_k if c in relevant)
    return hits / len(top_k)


def recall_at_k(recommended: list, relevant: set, k: int) -> float:
    if not relevant:
        return 0.0
    top_k = recommended[:k]
    hits = sum(1 for c in top_k if c in relevant)
    return hits / len(relevant)


def f1_at_k(recommended: list, relevant: set, k: int) -> float:
    p = precision_at_k(recommended, relevant, k)
    r = recall_at_k(recommended, relevant, k)
    if p + r == 0:
        return 0.0
    return 2 * p * r / (p + r)


def reciprocal_rank(recommended: list, relevant: set) -> float:
    for i, c in enumerate(recommended, start=1):
        if c in relevant:
            return 1.0 / i
    return 0.0


def mean_reciprocal_rank(all_recommended: list, all_relevant: list) -> float:
    """all_recommended / all_relevant: parallel lists, one entry per test case."""
    scores = [reciprocal_rank(r, rel) for r, rel in zip(all_recommended, all_relevant)]
    return sum(scores) / len(scores) if scores else 0.0


def evaluate_test_set(test_cases: list, k: int = 10) -> dict:
    """test_cases: list of {"recommended": [...], "relevant": {...}}"""
    precisions, recalls, f1s = [], [], []
    for case in test_cases:
        rec, rel = case["recommended"], set(case["relevant"])
        precisions.append(precision_at_k(rec, rel, k))
        recalls.append(recall_at_k(rec, rel, k))
        f1s.append(f1_at_k(rec, rel, k))
    n = len(test_cases) or 1
    return {
        "precision_at_k": sum(precisions) / n,
        "recall_at_k": sum(recalls) / n,
        "f1_at_k": sum(f1s) / n,
        "mrr": mean_reciprocal_rank([c["recommended"] for c in test_cases],
                                     [c["relevant"] for c in test_cases]),
        "n_cases": len(test_cases),
    }
