"""Seed real Udemy course links and curated YouTube videos.

Run from the backend directory (also called automatically by seed.py):
    python seed_links.py                     # all Udemy links + validated YouTube videos
    python seed_links.py --verified-only     # only Udemy links marked verified=true
    python seed_links.py --no-verify         # skip the YouTube oEmbed check (offline)

Source data: data/curated_links.json

What it does (idempotent):
* Udemy: for every course whose platform is Udemy and whose course_url is empty,
  a placeholder, or just a Udemy *search* page, set course_url to one specific
  Udemy course matched by the course's skills. A hand-set direct URL is never
  overwritten. The frontend CourseCard then shows "Open on Udemy" -> that course.
* YouTube: insert rows into curated_videos (skill -> video). The Videos page,
  course "Free videos" panels and Skill Gap/Roadmap show these first with a
  "Recommended" badge. Each id is checked with YouTube's no-key oEmbed endpoint,
  which also fills in the title and channel. Failing ids are skipped.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))

from app.database.db import SessionLocal, init_db
from app.models.models import Course, CuratedVideo
from app.services.links import is_real_url

JSON_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "curated_links.json")


def load_links():
    with open(JSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def _is_udemy_search_or_placeholder(url):
    if not is_real_url(url):
        return True
    return "udemy.com/courses/search" in url or "google.com/search" in url


# Broad skills lose to specific ones, so 'Python;Pandas' links the Pandas course.
GENERIC = ["api design", "data visualization", "data analysis", "machine learning", "devops",
           "cloud", "security", "mobile", "java", "javascript", "sql", "python"]  # most generic last


def _specificity(skill_name):
    n = skill_name.lower()
    return GENERIC.index(n) + 1 if n in GENERIC else 0


def seed_udemy_links(db, udemy_map, verified_only=False):
    usable = {
        skill.lower(): entry for skill, entry in udemy_map.items()
        if entry.get("verified") or not verified_only
    }
    updated = 0
    for course in db.query(Course).filter(Course.platform.ilike("udemy")).all():
        if not _is_udemy_search_or_placeholder(course.course_url):
            continue  # already has a real direct link
        for skill in sorted(course.skills, key=lambda k: _specificity(k.name)):
            entry = usable.get(skill.name.lower())
            if entry:
                course.course_url = entry["url"]
                updated += 1
                break
    db.commit()
    print(f"Udemy courses linked to a specific course: {updated}")


def youtube_oembed(video_id):
    """Return (title, channel) for an embeddable public video, else None."""
    watch = f"https://www.youtube.com/watch?v={video_id}"
    url = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(watch, safe="")
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.load(resp)
        return data.get("title"), data.get("author_name")
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError):
        return None


def seed_youtube_videos(db, videos, verify=True):
    inserted = skipped = 0
    for item in videos:
        vid, skill = item["video_id"], item["skill"]
        if db.query(CuratedVideo).filter(CuratedVideo.youtube_id == vid).first():
            continue
        title, channel = item.get("title"), item.get("channel")
        if verify:
            info = youtube_oembed(vid)
            if not info:
                print(f"  skipped {vid} ({skill}): not found / not embeddable / offline")
                skipped += 1
                continue
            title, channel = info
        if not title:
            print(f"  skipped {vid} ({skill}): no title (add one to the JSON or drop --no-verify)")
            skipped += 1
            continue
        db.add(CuratedVideo(youtube_id=vid, title=title[:255],
                            channel=(channel or "")[:120] or None, skill=skill))
        inserted += 1
    db.commit()
    print(f"Curated YouTube videos inserted: {inserted}, skipped: {skipped}")


def seed_links(db, verified_only=False, verify=True):
    data = load_links()
    seed_udemy_links(db, data.get("udemy", {}), verified_only)
    seed_youtube_videos(db, data.get("youtube", []), verify)


if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    try:
        seed_links(db,
                   verified_only="--verified-only" in sys.argv,
                   verify="--no-verify" not in sys.argv)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
