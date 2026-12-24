"""Heap-based Top-N selection for recommendation ranking.

Using a fixed-size min-heap of size k gives O(n log k) selection of the
top-k highest-scoring courses instead of an O(n log n) full sort.
"""
import heapq


def top_n_heap(scores: list, k: int) -> list:
    """Returns indices of the top-k scores, highest first.

    scores: list of floats (similarity scores), index = course index.
    """
    if k >= len(scores):
        return sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

    heap = []  # (score, index) min-heap of size k
    for i, s in enumerate(scores):
        if len(heap) < k:
            heapq.heappush(heap, (s, i))
        elif s > heap[0][0]:
            heapq.heapreplace(heap, (s, i))

    heap.sort(key=lambda x: x[0], reverse=True)
    return [i for _, i in heap]


class TopNTracker:
    """Incremental tracker: push scores one at a time, query top-n anytime."""

    def __init__(self, n: int):
        self.n = n
        self._heap = []  # min-heap of (score, item)

    def push(self, score: float, item):
        if len(self._heap) < self.n:
            heapq.heappush(self._heap, (score, item))
        elif score > self._heap[0][0]:
            heapq.heapreplace(self._heap, (score, item))

    def get_top(self) -> list:
        return [item for score, item in sorted(self._heap, key=lambda x: x[0], reverse=True)]
