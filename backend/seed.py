"""Seed the database from data/courses.csv.

Run from the backend directory:
    python seed.py                      # courses + goals + Udemy links + YouTube videos
    python seed.py --verified-only      # only Udemy links confirmed verified=true
    python seed.py --no-verify          # skip YouTube oEmbed check (offline)

The seeder is idempotent:
- Existing courses are updated from CSV (including course_url/platform/rating/etc.).
- New courses are inserted.
- Skills/categories/goals are created when missing.

The CSV contains real HTTP(S) URLs. For each course, the API also exposes
alternative links to Coursera, Udemy, edX, and free YouTube video search.
"""
import csv
import os
import sys
from urllib.parse import quote_plus

sys.path.insert(0, os.path.dirname(__file__))

from app.database.db import SessionLocal, init_db
from app.models.models import Course, Category, Skill, LearningGoal

CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "courses.csv")

LEARNING_GOALS = {
    "Data Scientist": "Python,SQL,Statistics,Pandas,NumPy,Machine Learning,Data Visualization,Deep Learning",
    "Web Developer": "HTML/CSS,JavaScript,React,Node.js,SQL",
    "ML Engineer": "Python,Machine Learning,Deep Learning,Statistics,Cloud",
    "Cloud/DevOps Engineer": "Cloud,AWS,Docker,DevOps,Security",
    "Mobile Developer": "Flutter,Mobile,JavaScript",
}


def get_or_create_category(db, name):
    cat = db.query(Category).filter(Category.name == name).first()
    if not cat:
        cat = Category(name=name)
        db.add(cat)
        db.commit()
        db.refresh(cat)
    return cat


def get_or_create_skill(db, name):
    sk = db.query(Skill).filter(Skill.name == name).first()
    if not sk:
        sk = Skill(name=name)
        db.add(sk)
        db.commit()
        db.refresh(sk)
    return sk


def build_platform_url(platform, title):
    """Return a real platform/search URL when a CSV row has no usable URL."""
    q = quote_plus(title.strip())
    p = (platform or "").strip().lower()

    if p == "coursera":
        return f"https://www.coursera.org/search?query={q}"
    if p == "udemy":
        return f"https://www.udemy.com/courses/search/?q={q}"
    if p == "edx":
        return f"https://www.edx.org/search?q={q}"

    domains = {
        "datacamp": "datacamp.com",
        "pluralsight": "pluralsight.com",
        "linkedin learning": "linkedin.com/learning",
    }
    domain = domains.get(p)
    if domain:
        return f"https://www.google.com/search?q=site%3A{quote_plus(domain)}+{q}"

    return f"https://www.google.com/search?q={q}"


def valid_http_url(url):
    url = (url or "").strip()
    return url.startswith("http://") or url.startswith("https://")


def seed_courses(db):
    inserted = 0
    updated = 0

    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            title = row["title"].strip()
            platform = row["platform"].strip() if row.get("platform") else None
            course_url = row.get("course_url", "").strip()

            # Safety net: never keep the old example.com placeholder.
            if not valid_http_url(course_url) or "example.com" in course_url.lower():
                course_url = build_platform_url(platform, title)

            category = get_or_create_category(db, row["category"].strip())
            skills = [
                get_or_create_skill(db, s.strip())
                for s in row["skills"].split(";")
                if s.strip()
            ]

            course = db.query(Course).filter(Course.title == title).first()

            if course:
                # Update existing rows so re-running seed.py actually applies CSV changes.
                course.description = row["description"]
                course.category_id = category.id
                course.difficulty_level = row["difficulty_level"]
                course.duration_hours = float(row["duration_hours"])
                course.platform = platform
                course.course_url = course_url
                course.rating = float(row["rating"])
                course.instructor = row["instructor"]
                course.skills = skills
                updated += 1
            else:
                course = Course(
                    title=title,
                    description=row["description"],
                    category_id=category.id,
                    difficulty_level=row["difficulty_level"],
                    duration_hours=float(row["duration_hours"]),
                    platform=platform,
                    course_url=course_url,
                    rating=float(row["rating"]),
                    instructor=row["instructor"],
                    skills=skills,
                )
                db.add(course)
                inserted += 1

        db.commit()

    print(f"Courses inserted: {inserted}")
    print(f"Courses updated:  {updated}")


def seed_goals(db):
    inserted = 0
    updated = 0

    for name, skills in LEARNING_GOALS.items():
        goal = db.query(LearningGoal).filter(LearningGoal.name == name).first()
        if goal:
            goal.required_skills = skills
            updated += 1
        else:
            db.add(LearningGoal(name=name, required_skills=skills))
            inserted += 1

    db.commit()
    print(f"Learning goals inserted: {inserted}")
    print(f"Learning goals updated:  {updated}")


if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    try:
        seed_courses(db)
        seed_goals(db)
        # Real Udemy course links + curated YouTube videos (data/curated_links.json).
        # seed_courses() resets course_url from the CSV, so this must run after it.
        from seed_links import seed_links
        seed_links(db,
                   verified_only="--verified-only" in sys.argv,
                   verify="--no-verify" not in sys.argv)
        print("Database seeding completed successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
