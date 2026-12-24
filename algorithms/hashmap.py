"""Fast O(1) lookup indexes built on Python dicts (hash maps).

Wraps raw dicts with a small typed interface so their role in the
architecture (fast user/course/skill lookup) is explicit and testable.
"""


class Index:
    def __init__(self):
        self._by_id = {}
        self._by_key = {}  # secondary index, e.g. by name/email

    def put(self, item_id, item, key=None):
        self._by_id[item_id] = item
        if key is not None:
            self._by_key[key] = item

    def get_by_id(self, item_id):
        return self._by_id.get(item_id)

    def get_by_key(self, key):
        return self._by_key.get(key)

    def all(self) -> list:
        return list(self._by_id.values())

    def __len__(self):
        return len(self._by_id)


def build_skill_index(skills: list) -> Index:
    idx = Index()
    for s in skills:
        idx.put(s["id"], s, key=s["name"].lower())
    return idx


def build_course_index(courses: list) -> Index:
    idx = Index()
    for c in courses:
        idx.put(c["id"], c, key=c["title"].lower())
    return idx


def build_user_index(users: list) -> Index:
    idx = Index()
    for u in users:
        idx.put(u["id"], u, key=u["email"].lower())
    return idx


def build_skill_to_courses_index(courses: list) -> dict:
    """Inverted index: skill name -> list of courses that teach it.

    Used by the roadmap builder to avoid re-scanning the entire course
    table once per phase (previously an O(phases * total_courses) pattern
    of repeated DB queries inside a loop). Building this once up front
    turns "find courses for skill X" into an O(1) dict lookup.
    """
    index: dict = {}
    for c in courses:
        for skill_name in c.get("skills", []):
            index.setdefault(skill_name, []).append(c)
    return index
