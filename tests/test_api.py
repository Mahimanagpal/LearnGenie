"""Black-box tests: exercise the real HTTP API exactly as the frontend
does, without knowing about the internals. Covers the areas the synopsis
names under Black Box Testing: registration/login, profile, skills,
courses, and admin-only access control.
"""
from app.models.models import User


def _register_and_login(client, email, password="testpass123", name="Test User"):
    client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ---------- Auth ----------

def test_register_then_login_returns_a_token(client):
    resp = client.post("/api/auth/register", json={
        "name": "Alice", "email": "alice@example.com", "password": "secret123",
    })
    assert resp.status_code == 200

    resp = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "secret123"})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_cannot_register_the_same_email_twice(client):
    payload = {"name": "Bob", "email": "bob@example.com", "password": "secret123"}
    first = client.post("/api/auth/register", json=payload)
    second = client.post("/api/auth/register", json=payload)

    assert first.status_code == 200
    assert second.status_code == 400


def test_login_with_wrong_password_is_rejected(client):
    client.post("/api/auth/register", json={
        "name": "Carl", "email": "carl@example.com", "password": "correctpw",
    })
    resp = client.post("/api/auth/login", json={"email": "carl@example.com", "password": "wrongpw"})
    assert resp.status_code == 401


# ---------- Profile & skills ----------

def test_protected_endpoint_rejects_missing_token(client):
    resp = client.get("/api/users/me")
    assert resp.status_code == 401


def test_get_me_returns_the_logged_in_users_profile(client):
    headers = _register_and_login(client, email="dana@example.com")
    resp = client.get("/api/users/me", headers=headers)

    assert resp.status_code == 200
    assert resp.json()["email"] == "dana@example.com"


def test_add_and_then_list_a_skill(client):
    headers = _register_and_login(client, email="erin@example.com")

    resp = client.post("/api/users/skills", headers=headers,
                        json={"skill_name": "Python", "level": "Beginner", "years": 1})
    assert resp.status_code == 200
    assert resp.json()["skill_name"] == "Python"

    resp = client.get("/api/users/skills", headers=headers)
    assert "Python" in [s["skill_name"] for s in resp.json()]


# ---------- Courses ----------

def test_course_listing_is_public_and_returns_a_list(client):
    resp = client.get("/api/courses")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_getting_a_nonexistent_course_returns_404(client):
    resp = client.get("/api/courses/999999")
    assert resp.status_code == 404


# ---------- Skill gap requires a career goal ----------

def test_skill_gap_without_a_career_goal_returns_400(client):
    headers = _register_and_login(client, email="frank@example.com")
    resp = client.get("/api/skill-gap", headers=headers)
    assert resp.status_code == 400


# ---------- Admin access control ----------

def test_non_admin_cannot_access_admin_stats(client):
    headers = _register_and_login(client, email="grace@example.com")
    resp = client.get("/api/admin/stats", headers=headers)
    assert resp.status_code == 403


def test_admin_can_access_admin_stats_after_being_promoted(client, db_session):
    headers = _register_and_login(client, email="henry@example.com")

    # Promote to admin directly in the test DB (mirrors the real
    # `UPDATE users SET role='admin'` you'd run in psql).
    user = db_session.query(User).filter(User.email == "henry@example.com").first()
    user.role = "admin"
    db_session.commit()

    resp = client.get("/api/admin/stats", headers=headers)
    assert resp.status_code == 200
    assert "total_users" in resp.json()


def test_list_goals_is_public(client):
    resp = client.get("/api/goals")
    assert resp.status_code == 200
    names = [g["name"] for g in resp.json()]
    assert "Web Developer" in names


def test_list_skills_is_public(client):
    resp = client.get("/api/skills")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_update_career_goal_then_skill_gap_works(client):
    """Mirrors the real onboarding flow: PUT /api/users/me?career_goal=... then
    GET /api/skill-gap should succeed afterward instead of 400ing."""
    headers = _register_and_login(client, email="julia@example.com")

    resp = client.put("/api/users/me", params={"career_goal": "Web Developer"}, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["career_goal"] == "Web Developer"

    resp = client.get("/api/skill-gap", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["goal"] == "Web Developer"


def test_admin_activity_logs_include_joined_user_name(client, db_session):
    """Covers the hashmap-based join in admin.py: each log line should carry
    the acting user's name, not just their raw user_id."""
    headers = _register_and_login(client, email="ivy@example.com", name="Ivy Admin")

    user = db_session.query(User).filter(User.email == "ivy@example.com").first()
    user.role = "admin"
    db_session.commit()

    client.post("/api/progress/activity", headers=headers,
                json={"activity_type": "viewed", "resource": "course:1"})

    resp = client.get("/api/admin/activity-logs", headers=headers)
    assert resp.status_code == 200
    logs = resp.json()
    assert any(log["user_name"] == "Ivy Admin" for log in logs)


# ---------- Growth chart data + course search by skill ----------

def _make_course(db_session, title, skill_names):
    from app.models.models import Course, Category, Skill
    cat = db_session.query(Category).filter(Category.name == "Growth Test").first() or Category(name="Growth Test")
    skills = []
    for n in skill_names:
        sk = db_session.query(Skill).filter(Skill.name == n).first() or Skill(name=n)
        skills.append(sk)
    course = Course(title=title, description="d", category=cat, skills=skills,
                    difficulty_level="Beginner", duration_hours=1, platform="Udemy")
    db_session.add(course)
    db_session.commit()
    return course.id


def test_growth_changes_when_a_course_is_completed(client, db_session):
    headers = _register_and_login(client, email="growth@example.com")
    client.put("/api/users/me", params={"career_goal": "Web Developer"}, headers=headers)
    first_skill = client.get("/api/skill-gap", headers=headers).json()["items"][0]["skill"]
    cid = _make_course(db_session, "Growth Course", [first_skill])

    g0 = client.get("/api/skill-gap/growth", headers=headers).json()
    item0 = next(s for s in g0["skills"] if s["skill"] == first_skill)
    assert item0["status"] == "missing" and item0["progress"] == 0

    client.post("/api/progress", headers=headers,
                json={"course_id": cid, "status": "in_progress", "percent_complete": 50})
    g1 = client.get("/api/skill-gap/growth", headers=headers).json()
    item1 = next(s for s in g1["skills"] if s["skill"] == first_skill)
    assert item1["status"] == "in_progress" and item1["progress"] == 50
    assert g1["overall_percent"] > g0["overall_percent"]

    client.post("/api/progress", headers=headers,
                json={"course_id": cid, "status": "completed", "percent_complete": 100})
    g2 = client.get("/api/skill-gap/growth", headers=headers).json()
    item2 = next(s for s in g2["skills"] if s["skill"] == first_skill)
    assert item2["status"] == "acquired" and item2["progress"] == 100
    assert g2["overall_percent"] > g1["overall_percent"]
    assert sum(p["completed"] for p in g2["timeline"]) == 1
    # skill-gap itself now agrees
    gap = client.get("/api/skill-gap", headers=headers).json()
    assert next(i for i in gap["items"] if i["skill"] == first_skill)["available"] is True


def test_course_search_matches_skill_names(client, db_session):
    _make_course(db_session, "Totally Unrelated Title", ["ZetaSkill"])
    resp = client.get("/api/courses", params={"q": "zetaskill"})
    assert resp.status_code == 200
    assert any(c["title"] == "Totally Unrelated Title" for c in resp.json())


# ---------- Admin course CRUD ----------

def _as_admin(client, db_session, email):
    headers = _register_and_login(client, email=email)
    db_session.query(User).filter(User.email == email).update({"role": "admin"})
    db_session.commit()
    return headers


def test_non_admin_cannot_create_course(client):
    headers = _register_and_login(client, email="notadmin@example.com")
    resp = client.post("/api/courses", headers=headers, json={
        "title": "x", "description": "x", "category_name": "x", "skills": [],
    })
    assert resp.status_code == 403


def test_admin_can_create_update_and_delete_a_course(client, db_session):
    headers = _as_admin(client, db_session, "courseadmin@example.com")

    created = client.post("/api/courses", headers=headers, json={
        "title": "Admin Created Course", "description": "desc", "category_name": "Testing",
        "difficulty_level": "Beginner", "duration_hours": 5, "skills": ["AdminSkillA"],
    }).json()
    assert created["category_name"] == "Testing"
    assert created["skills"] == ["AdminSkillA"]
    course_id = created["id"]

    # The fix: PUT must actually persist category/skill changes, not silently drop them.
    updated = client.put(f"/api/courses/{course_id}", headers=headers, json={
        "title": "Admin Created Course (edited)", "description": "desc2", "category_name": "Updated Category",
        "difficulty_level": "Advanced", "duration_hours": 8, "skills": ["AdminSkillB", "AdminSkillC"],
    }).json()
    assert updated["title"] == "Admin Created Course (edited)"
    assert updated["category_name"] == "Updated Category"
    assert set(updated["skills"]) == {"AdminSkillB", "AdminSkillC"}

    resp = client.delete(f"/api/courses/{course_id}", headers=headers)
    assert resp.status_code == 200
    assert client.get(f"/api/courses/{course_id}").status_code == 404
