"""Text preprocessing for the content-based recommender."""
import re

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with",
    "is", "are", "this", "that", "it", "as", "be", "by", "from", "at",
}


def clean_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str) -> list:
    return [t for t in clean_text(text).split(" ") if t and t not in STOPWORDS]


def build_course_document(title: str, description: str, skills: list, category: str,
                           learning_outcomes: str = "") -> str:
    """Combine course fields into a single text document for TF-IDF."""
    parts = [title, description, " ".join(skills), category, learning_outcomes]
    return " ".join(p for p in parts if p)


def build_user_document(skills: list, interests: list, goal: str,
                         history_titles: list = None) -> str:
    """Combine a user's profile into a single text document for TF-IDF."""
    parts = [" ".join(skills), " ".join(interests), goal, " ".join(history_titles or [])]
    return " ".join(p for p in parts if p)
