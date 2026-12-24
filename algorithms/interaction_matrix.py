"""Sparse user-course interaction matrix.

Rows = users, columns = courses, values = interaction strength
(e.g. 1 = viewed, 2 = started, 3 = completed). Built with scipy's sparse
matrix so it scales to a large catalog without O(users * courses) memory.
Currently used for analytics/reporting; kept ready for future
collaborative filtering (see project scope notes).
"""
from scipy.sparse import lil_matrix
import numpy as np


class InteractionMatrix:
    def __init__(self, n_users: int, n_courses: int):
        self.matrix = lil_matrix((n_users, n_courses), dtype=np.float32)
        self.user_index = {}   # user_id -> row
        self.course_index = {}  # course_id -> col

    def _row(self, user_id) -> int:
        if user_id not in self.user_index:
            self.user_index[user_id] = len(self.user_index)
        return self.user_index[user_id]

    def _col(self, course_id) -> int:
        if course_id not in self.course_index:
            self.course_index[course_id] = len(self.course_index)
        return self.course_index[course_id]

    def record(self, user_id, course_id, strength: float = 1.0):
        r, c = self._row(user_id), self._col(course_id)
        if r >= self.matrix.shape[0] or c >= self.matrix.shape[1]:
            self._grow(r + 1, c + 1)
        self.matrix[r, c] = max(self.matrix[r, c], strength)

    def _grow(self, rows: int, cols: int):
        new = lil_matrix((max(rows, self.matrix.shape[0]),
                           max(cols, self.matrix.shape[1])), dtype=np.float32)
        new[:self.matrix.shape[0], :self.matrix.shape[1]] = self.matrix
        self.matrix = new

    def to_csr(self):
        return self.matrix.tocsr()

    def most_active_users(self, n: int = 10) -> list:
        totals = np.asarray(self.matrix.sum(axis=1)).flatten()
        top_idx = np.argsort(-totals)[:n]
        reverse_idx = {v: k for k, v in self.user_index.items()}
        return [(reverse_idx[i], float(totals[i])) for i in top_idx]
