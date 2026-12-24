"""Tests for outbound course links and the YouTube video integration.

YouTube is never contacted: requests.get is monkeypatched with canned
responses, so these tests need no API key and no internet.
"""
import pytest

from app.models.models import Course, Category, User
from app.services import youtube
from app.services.links import build_course_links, clean_course_url, is_real_url


# ---------------- links ----------------

def test_placeholder_urls_are_not_real():
    assert not is_real_url("https://example.com/python-basics")
    assert not is_real_url("")
    assert not is_real_url(None)
    assert not is_real_url("ftp://coursera.org/x")
    assert is_real_url("https://www.coursera.org/learn/python")


def test_placeholder_course_url_falls_back_to_platform_search():
    links = build_course_links("Python Basics", "Coursera", "https://example.com/python-basics")
    primary = links[0]
    assert primary["primary"] is True
    assert primary["kind"] == "search"
    assert primary["url"] == "https://www.coursera.org/search?query=Python+Basics"
    # Coursera is the primary, so it must not be repeated as an alternative
    assert [l["platform"] for l in links].count("Coursera") == 1


def test_real_course_url_is_used_directly():
    url = "https://www.udemy.com/course/the-complete-python-bootcamp/"
    links = build_course_links("Python Bootcamp", "udemy", url)  # platform is case-insensitive
    assert links[0] == {"platform": "Udemy", "label": "Open on Udemy", "url": url,
                        "kind": "direct", "primary": True}


def test_links_always_include_big_three_and_youtube():
    links = build_course_links("SQL Fundamentals", "DataCamp", None)
    platforms = [l["platform"] for l in links]
    for p in ("Coursera", "Udemy", "edX", "YouTube"):
        assert p in platforms
    assert links[0]["platform"] == "DataCamp" and links[0]["primary"]


def test_titles_with_special_characters_are_url_encoded():
    links = build_course_links("C++ & Data Structures", "edX", None)
    assert "C%2B%2B+%26+Data+Structures" in links[0]["url"]


def test_clean_course_url():
    assert clean_course_url("https://example.com/x") is None
    assert clean_course_url(" https://www.edx.org/course/x ") == "https://www.edx.org/course/x"


def test_courses_endpoint_returns_links(client, db_session):
    cat = Category(name="LinkTest")
    db_session.add(cat)
    db_session.commit()
    db_session.add(Course(title="Links Course", description="d", category_id=cat.id,
                          platform="Coursera", course_url="https://example.com/x"))
    db_session.commit()

    resp = client.get("/api/courses", params={"q": "Links Course"})
    assert resp.status_code == 200
    course = resp.json()[0]
    assert course["course_url"] is None  # placeholder hidden
    assert course["links"][0]["primary"] is True
    assert course["links"][0]["url"].startswith("https://www.coursera.org/search")


# ---------------- youtube helpers ----------------

@pytest.mark.parametrize("value", [
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://www.youtube.com/watch?feature=share&v=dQw4w9WgXcQ",
    "https://youtu.be/dQw4w9WgXcQ?t=10",
    "https://www.youtube.com/embed/dQw4w9WgXcQ",
    "https://www.youtube.com/shorts/dQw4w9WgXcQ",
    "dQw4w9WgXcQ",
])
def test_parse_video_id(value):
    assert youtube.parse_video_id(value) == "dQw4w9WgXcQ"


def test_parse_video_id_rejects_garbage():
    assert youtube.parse_video_id("https://example.com/video") is None
    assert youtube.parse_video_id("") is None


def test_iso_duration_formatting():
    assert youtube._parse_iso_duration("PT1H2M3S") == 3723
    assert youtube._format_duration(3723) == "1:02:03"
    assert youtube._format_duration(185) == "3:05"
    assert youtube._format_duration(0) == ""


# ---------------- /api/videos/search ----------------

class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload, self.status_code = payload, status

    def json(self):
        return self._payload


def _fake_youtube(calls):
    def fake_get(url, params=None, timeout=None):
        calls.append(url)
        if url == youtube.SEARCH_URL:
            return FakeResponse({"items": [{
                "id": {"videoId": "AAAAAAAAAAA"},
                "snippet": {"title": "Python &amp; Friends &#39;Tutorial&#39;", "channelTitle": "Chan",
                            "description": "d", "publishedAt": "2024-01-01T00:00:00Z",
                            "thumbnails": {"medium": {"url": "https://i.ytimg.com/vi/AAAAAAAAAAA/mq.jpg"}}},
            }]})
        if url == youtube.VIDEOS_URL:
            return FakeResponse({"items": [{
                "id": "AAAAAAAAAAA",
                "snippet": {"title": "x"},
                "contentDetails": {"duration": "PT12M5S"},
                "statistics": {"viewCount": "1234"},
            }]})
        raise AssertionError(url)
    return fake_get


@pytest.fixture(autouse=True)
def _reset_youtube(monkeypatch):
    youtube.clear_cache()
    yield
    youtube.clear_cache()


def test_search_without_api_key_falls_back_to_keyless_search(client, monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", "your_youtube_data_api_v3_key")  # the .env placeholder
    page = (
        '<script>var ytInitialData = {"x":[{"videoRenderer":{"videoId":"BBBBBBBBBBB",'
        '"title":{"runs":[{"text":"HTML Crash Course"}]},'
        '"ownerText":{"runs":[{"text":"Some Channel"}]},'
        '"lengthText":{"simpleText":"1:02:03"},'
        '"viewCountText":{"simpleText":"1,234 views"}}}]};</script>'
    )

    class Resp:
        status_code = 200
        text = page

    monkeypatch.setattr(youtube.requests, "get", lambda *a, **k: Resp())
    resp = client.get("/api/videos/search", params={"q": "html"})
    assert resp.status_code == 200
    body = resp.json()
    assert "error" not in body
    v = body["results"][0]
    assert v["video_id"] == "BBBBBBBBBBB" and v["title"] == "HTML Crash Course"
    assert v["duration"] == "1:02:03" and v["view_count"] == 1234


def test_search_degrades_gracefully_when_youtube_unreachable(client, monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", "your_youtube_data_api_v3_key")

    def boom(*a, **k):
        raise youtube.requests.RequestException("offline")

    monkeypatch.setattr(youtube.requests, "get", boom)
    resp = client.get("/api/videos/search", params={"q": "python"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["error"] == "upstream_error"
    assert body["fallback_url"].startswith("https://www.youtube.com/results")


def test_search_returns_embeddable_metadata_and_decodes_entities(client, monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", "real-looking-key")
    calls = []
    monkeypatch.setattr(youtube.requests, "get", _fake_youtube(calls))

    resp = client.get("/api/videos/search", params={"q": "python decode"})
    assert resp.status_code == 200
    v = resp.json()["results"][0]
    assert v["video_id"] == "AAAAAAAAAAA"
    assert v["title"] == "Python & Friends 'Tutorial'"
    assert v["embed_url"] == "https://www.youtube-nocookie.com/embed/AAAAAAAAAAA"
    assert v["duration"] == "12:05"
    assert v["view_count"] == 1234


def test_search_requests_embeddable_videos_only(client, monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", "real-looking-key")
    seen_params = {}

    def fake_get(url, params=None, timeout=None):
        if url == youtube.SEARCH_URL:
            seen_params.update(params)
            return FakeResponse({"items": []})
        return FakeResponse({"items": []})

    monkeypatch.setattr(youtube.requests, "get", fake_get)
    client.get("/api/videos/search", params={"q": "embeddable check"})
    assert seen_params["videoEmbeddable"] == "true"
    assert seen_params["type"] == "video"


def test_search_results_are_cached(client, monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", "real-looking-key")
    calls = []
    monkeypatch.setattr(youtube.requests, "get", _fake_youtube(calls))

    client.get("/api/videos/search", params={"q": "cache me"})
    client.get("/api/videos/search", params={"q": "Cache Me "})  # same query, different case/space
    assert calls.count(youtube.SEARCH_URL) == 1  # 100-unit call made only once


def test_quota_exceeded_is_reported_not_crashed(client, monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", "real-looking-key")
    monkeypatch.setattr(
        youtube.requests, "get",
        lambda *a, **k: FakeResponse({"error": {"errors": [{"reason": "quotaExceeded"}]}}, status=403),
    )
    resp = client.get("/api/videos/search", params={"q": "quota test"})
    assert resp.status_code == 200
    assert resp.json()["error"] == "quota_exceeded"


# ---------------- curated videos ----------------

def _admin_headers(client, db_session, email):
    client.post("/api/auth/register", json={"name": "Adm", "email": email, "password": "secret123"})
    token = client.post("/api/auth/login", json={"email": email, "password": "secret123"}).json()["access_token"]
    db_session.query(User).filter(User.email == email).update({"role": "admin"})
    db_session.commit()
    return {"Authorization": f"Bearer {token}"}


def test_curated_video_requires_admin(client):
    client.post("/api/auth/register", json={"name": "S", "email": "stud@example.com", "password": "secret123"})
    token = client.post("/api/auth/login", json={"email": "stud@example.com", "password": "secret123"}).json()["access_token"]
    resp = client.post("/api/videos/curated", headers={"Authorization": f"Bearer {token}"},
                       json={"url": "dQw4w9WgXcQ", "skill": "Python", "title": "t"})
    assert resp.status_code == 403


def test_curated_videos_show_up_first_and_work_without_api_key(client, db_session, monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", "")  # no key at all
    headers = _admin_headers(client, db_session, "curator@example.com")

    resp = client.post("/api/videos/curated", headers=headers, json={
        "url": "https://youtu.be/dQw4w9WgXcQ", "skill": "Rust", "title": "Rust Crash Course",
    })
    assert resp.status_code == 200, resp.text
    curated_id = resp.json()["id"]

    # duplicate rejected
    dup = client.post("/api/videos/curated", headers=headers,
                      json={"url": "dQw4w9WgXcQ", "skill": "Rust", "title": "again"})
    assert dup.status_code == 400

    # matches both 'Rust' and a longer query containing the skill
    for q in ("Rust", "rust programming"):
        body = client.get("/api/videos/search", params={"q": q}).json()
        assert body["results"][0]["video_id"] == "dQw4w9WgXcQ"
        assert body["results"][0]["source"] == "curated"

    assert client.delete(f"/api/videos/curated/{curated_id}", headers=headers).status_code == 200
    assert client.get("/api/videos/curated", params={"skill": "Rust"}).json() == []


def test_curated_rejects_bad_url(client, db_session):
    headers = _admin_headers(client, db_session, "curator2@example.com")
    resp = client.post("/api/videos/curated", headers=headers,
                       json={"url": "https://example.com/nope", "skill": "Go", "title": "x"})
    assert resp.status_code == 400


def test_recommended_links_added_on_any_platform():
    # DataCamp course: own platform search stays primary, curated links are extra.
    links = build_course_links("Pandas Essentials", "DataCamp", None, ["Pandas", "Python"])
    assert links[0]["primary"] and links[0]["kind"] == "search"
    rec = [l for l in links if l["kind"] == "recommended"]
    assert 1 <= len(rec) <= 4
    assert all(l["url"].startswith("http") and not l["primary"] for l in rec)
    assert len({l["url"] for l in rec}) == len(rec)


def test_no_recommended_links_without_matching_skill():
    links = build_course_links("Swift Basics", "Udemy", None, ["Swift"])
    assert not [l for l in links if l["kind"] == "recommended"]
    assert build_course_links("X", "Udemy", None) == build_course_links("X", "Udemy", None, [])
