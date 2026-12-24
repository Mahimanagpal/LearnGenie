"""Unit tests for ml/ — the content-based recommendation engine
(TF-IDF + cosine similarity) named in the synopsis. Pure Python, no DB.
"""
import numpy as np
import pytest

from ml.preprocessing import clean_text, tokenize, build_course_document
from ml.tfidf_model import TfidfModel
from ml.similarity import similarity_matrix, top_n_indices
from ml.recommender import Recommender


# ---------- Preprocessing ----------

def test_clean_text_lowercases_and_strips_punctuation():
    assert clean_text("Hello, World! 123") == "hello world 123"


def test_tokenize_removes_stopwords():
    tokens = tokenize("Learn Python and the basics of Data Analysis")
    assert "the" not in tokens
    assert "and" not in tokens
    assert "python" in tokens


def test_build_course_document_combines_all_fields():
    doc = build_course_document("Python Basics", "Learn Python", ["Python"], "Programming")
    assert "Python Basics" in doc
    assert "Programming" in doc


# ---------- TF-IDF ----------

def test_tfidf_model_fit_transform_produces_a_vocabulary():
    model = TfidfModel()
    docs = ["python programming basics", "javascript web development", "python data science"]
    matrix = model.fit_transform(docs)

    assert matrix.shape[0] == 3
    assert model.vocabulary_size() > 0


def test_tfidf_model_transform_before_fit_raises():
    model = TfidfModel()
    with pytest.raises(RuntimeError):
        model.transform(["some text"])


# ---------- Cosine similarity ----------

def test_similarity_matrix_scores_matching_document_higher():
    model = TfidfModel()
    docs = ["python data science course", "javascript web development course"]
    matrix = model.fit_transform(docs)
    user_vec = model.transform(["python data science course"])

    scores = similarity_matrix(user_vec, matrix)

    assert scores[0] > scores[1]


def test_top_n_indices_orders_by_score_descending():
    scores = np.array([0.2, 0.9, 0.5])
    assert top_n_indices(scores, n=2) == [1, 2]


# ---------- Recommender (end-to-end content-based pipeline) ----------

def _sample_courses():
    return [
        {"id": 1, "title": "Python for Data Science", "description": "pandas numpy data analysis",
         "skills": ["Python", "Pandas"], "category": "Data Science", "rating": 4.5,
         "difficulty_level": "Intermediate"},
        {"id": 2, "title": "Guitar for Beginners", "description": "learn guitar chords and songs",
         "skills": ["Music"], "category": "Music", "rating": 4.9, "difficulty_level": "Beginner"},
    ]


def test_recommender_cold_start_falls_back_to_popularity_ranking():
    rec = Recommender().index_courses(_sample_courses())

    results = rec.recommend(user_skills=[], interests=[], goal="", history_titles=None, top_n=2)

    assert results[0]["id"] == 2  # higher-rated course (4.9) wins with no profile signal


def test_recommender_personalized_ranks_matching_skill_higher():
    rec = Recommender().index_courses(_sample_courses())

    results = rec.recommend(user_skills=["Python"], interests=["data science"],
                             goal="Data Scientist", top_n=2)

    assert results[0]["id"] == 1  # matches the user's skill/profile despite lower rating


def test_recommender_respects_difficulty_filter():
    rec = Recommender().index_courses(_sample_courses())

    results = rec.recommend(user_skills=["Python"], interests=[], goal="", top_n=10,
                             difficulty="Beginner")

    assert all(c["difficulty_level"] == "Beginner" for c in results)


def test_recommender_explain_mentions_the_overlapping_skill():
    course = {"skills": ["Python", "SQL"]}
    reason = Recommender.explain(course, user_skills=["Python"], goal_required_skills=[],
                                  goal_name="Data Scientist")
    assert "Python" in reason
