"""Unit tests for algorithms/ — the Data Structures layer named in the
synopsis (Graph, Heap, HashMap, Matrix). Pure Python, no DB required.
"""
import pytest

from algorithms.graph import Graph
from algorithms.heap import top_n_heap, TopNTracker
from algorithms.hashmap import (
    Index, build_user_index, build_skill_to_courses_index,
)
from algorithms.interaction_matrix import InteractionMatrix


# ---------- Graph (course prerequisites / roadmap ordering) ----------

def test_graph_topological_order_respects_prerequisites():
    g = Graph()
    g.add_edge("Python", "Data Analysis")
    g.add_edge("Data Analysis", "Machine Learning")
    order = g.topological_order()
    assert order.index("Python") < order.index("Data Analysis")
    assert order.index("Data Analysis") < order.index("Machine Learning")


def test_graph_detects_cycle():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "A")
    with pytest.raises(ValueError):
        g.topological_order()


def test_graph_roadmap_for_goal_filters_to_required_skills_only():
    g = Graph()
    g.add_edge("Python", "Data Analysis")
    g.add_edge("Data Analysis", "Machine Learning")
    g.add_node("Unrelated Skill")

    roadmap = g.roadmap_for_goal(["Python", "Machine Learning"])

    assert set(roadmap) == {"Python", "Machine Learning"}
    assert roadmap.index("Python") < roadmap.index("Machine Learning")


# ---------- Heap (Top-N recommendation ranking) ----------

def test_top_n_heap_returns_highest_scores_first():
    scores = [0.1, 0.9, 0.5, 0.7, 0.3]
    assert top_n_heap(scores, k=3) == [1, 3, 2]  # indices of 0.9, 0.7, 0.5


def test_top_n_heap_k_greater_than_len_returns_full_sorted_order():
    scores = [0.2, 0.8]
    assert top_n_heap(scores, k=5) == [1, 0]


def test_top_n_tracker_keeps_only_the_best_n_incrementally():
    tracker = TopNTracker(2)
    for score, item in [(0.1, "a"), (0.9, "b"), (0.5, "c")]:
        tracker.push(score, item)
    assert tracker.get_top() == ["b", "c"]


# ---------- HashMap (fast lookup indexes) ----------

def test_index_lookup_by_id_and_key():
    idx = Index()
    idx.put(1, {"id": 1, "name": "Python"}, key="python")
    idx.put(2, {"id": 2, "name": "SQL"}, key="sql")

    assert idx.get_by_id(1)["name"] == "Python"
    assert idx.get_by_key("sql")["name"] == "SQL"
    assert len(idx) == 2


def test_build_user_index_keys_are_lowercased_email():
    users = [{"id": 1, "email": "A@Example.com"}, {"id": 2, "email": "b@example.com"}]
    idx = build_user_index(users)

    assert idx.get_by_id(1)["email"] == "A@Example.com"
    assert idx.get_by_key("a@example.com")["id"] == 1


def test_build_skill_to_courses_index_groups_courses_by_skill():
    courses = [
        {"id": 1, "title": "HTML Basics", "skills": ["HTML/CSS"]},
        {"id": 2, "title": "React Guide", "skills": ["JavaScript", "React"]},
        {"id": 3, "title": "JS Fundamentals", "skills": ["JavaScript"]},
    ]
    index = build_skill_to_courses_index(courses)

    assert {c["id"] for c in index["JavaScript"]} == {2, 3}
    assert [c["id"] for c in index["HTML/CSS"]] == [1]
    assert "Node.js" not in index  # skill nobody teaches isn't present


# ---------- Interaction Matrix (Big Data / user-course engagement) ----------

def test_interaction_matrix_ranks_users_by_total_engagement():
    matrix = InteractionMatrix(n_users=3, n_courses=3)
    matrix.record(user_id=1, course_id=10, strength=1.0)
    matrix.record(user_id=1, course_id=11, strength=3.0)  # user 1 total = 4.0
    matrix.record(user_id=2, course_id=10, strength=1.0)  # user 2 total = 1.0

    top = matrix.most_active_users(n=2)

    assert top[0] == (1, 4.0)
    assert top[1][0] == 2


def test_interaction_matrix_keeps_max_strength_for_repeated_interaction():
    matrix = InteractionMatrix(n_users=2, n_courses=2)
    matrix.record(user_id=1, course_id=10, strength=1.0)  # e.g. "started"
    matrix.record(user_id=1, course_id=10, strength=3.0)  # e.g. later "completed"

    top = matrix.most_active_users(n=1)
    assert top[0] == (1, 3.0)  # should reflect the higher strength, not 1.0 + 3.0
