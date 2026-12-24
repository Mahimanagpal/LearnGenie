"""Content-based recommendation engine.

Pipeline: course documents -> TF-IDF -> cosine similarity vs. user profile
-> rank -> top-N (via heap in algorithms/heap.py for the final selection step).
"""
try:
    from ml.tfidf_model import TfidfModel
    from ml.preprocessing import build_course_document, build_user_document
    from ml.similarity import similarity_matrix
    from algorithms.heap import top_n_heap
except ImportError:
    # Running this file directly (e.g. `python recommender.py` from inside
    # ml/) rather than as part of the `ml` package - fall back to sibling
    # imports, adding proj/ (the parent of ml/) to sys.path just enough to
    # resolve the separate `algorithms` package too.
    import os
    import sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
    from tfidf_model import TfidfModel
    from preprocessing import build_course_document, build_user_document
    from similarity import similarity_matrix
    from algorithms.heap import top_n_heap


class Recommender:
    def __init__(self):
        self.model = TfidfModel()
        self.courses = []          # list of course dicts
        self.course_matrix = None

    def index_courses(self, courses: list):
        """courses: list of dicts with keys title, description, skills, category, learning_outcomes"""
        self.courses = courses
        docs = [
            build_course_document(
                c["title"], c["description"], c.get("skills", []),
                c.get("category", ""), c.get("learning_outcomes", "")
            )
            for c in courses
        ]
        self.course_matrix = self.model.fit_transform(docs)
        return self

    def recommend(self, user_skills: list, interests: list, goal: str,
                   history_titles: list = None, top_n: int = 10,
                   difficulty: str = None) -> list:
        if not self.courses:
            return []

        # Cold start: brand-new user with no skills/interests/history -> popularity fallback
        if not user_skills and not interests and not history_titles:
            ranked = sorted(self.courses, key=lambda c: c.get("rating", 0), reverse=True)
            candidates = ranked
        else:
            user_doc = build_user_document(user_skills, interests, goal, history_titles)
            user_vec = self.model.transform([user_doc])
            scores = similarity_matrix(user_vec, self.course_matrix)
            top_idx = top_n_heap(scores.tolist(), k=len(scores))  # full ranking, heap-based
            candidates = [
                {**self.courses[i], "score": float(scores[i])} for i in top_idx
            ]

        if difficulty and difficulty != "any":
            candidates = [c for c in candidates if c.get("difficulty_level") == difficulty]

        return candidates[:top_n]

    @staticmethod
    def explain(course: dict, user_skills: list, goal_required_skills: list, goal_name: str = "") -> str:
        overlap = [s for s in course.get("skills", []) if s in user_skills or s in goal_required_skills]
        if overlap:
            return f"Recommended because you selected/need: {', '.join(overlap[:3])}"
        return f"Recommended based on your learning goal: {goal_name}" if goal_name else "Recommended for you"


if __name__ == "__main__":
    # Quick standalone smoke test: `python recommender.py` from inside ml/.
    courses = [
        {"id": 1, "title": "Python Basics", "description": "learn python syntax and basics",
         "skills": ["Python"], "category": "Programming", "rating": 4.5, "difficulty_level": "Beginner"},
        {"id": 2, "title": "React Guide", "description": "build web apps with react",
         "skills": ["React", "JavaScript"], "category": "Web Development", "rating": 4.7, "difficulty_level": "Intermediate"},
    ]
    rec = Recommender().index_courses(courses)
    results = rec.recommend(user_skills=["Python"], interests=[], goal="", top_n=2)
    print(f"Indexed {len(courses)} courses. Top pick for a Python learner: {results[0]['title']}")
    print("Recommender module working correctly.")
