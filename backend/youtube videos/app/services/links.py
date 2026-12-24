"""Builds outbound links to real learning platforms for a course.

Nothing here is downloaded or scraped. We only construct URLs:

* If a course has a REAL `course_url` (an admin pasted the actual Coursera /
  Udemy / edX page), we use it as the primary "direct" link.
* Otherwise (e.g. the placeholder https://example.com/... URLs in the sample
  CSV) we fall back to that platform's own search page for the course title,
  so the user always lands on a working page.
* We also add "also find it on ..." links to the big three marketplaces and a
  free-video YouTube search.

Platform search URLs for Coursera, Udemy and edX are their native search pages.
For platforms where a stable native search URL isn't guaranteed, we use a
Google `site:` search, which always works. To change one, edit PLATFORMS.
"""
from typing import List, Optional
from urllib.parse import quote_plus, urlparse

PLACEHOLDER_HOSTS = {"example.com", "www.example.com", "localhost"}

_GOOGLE_SITE = "https://www.google.com/search?q=site%3A{site}+{q}"

# canonical name -> (display label, search-url template with {q})
PLATFORMS = {
    "Coursera": ("Coursera", "https://www.coursera.org/search?query={q}"),
    "Udemy": ("Udemy", "https://www.udemy.com/courses/search/?q={q}"),
    "edX": ("edX", "https://www.edx.org/search?q={q}"),
    "DataCamp": ("DataCamp", _GOOGLE_SITE.replace("{site}", "datacamp.com")),
    "Pluralsight": ("Pluralsight", _GOOGLE_SITE.replace("{site}", "pluralsight.com")),
    "LinkedIn Learning": (
        "LinkedIn Learning",
        _GOOGLE_SITE.replace("{site}", "linkedin.com/learning"),
    ),
}
_BY_LOWER = {name.lower(): name for name in PLATFORMS}

# Always offered as alternatives (unless it is already the primary link).
ALTERNATIVES = ["Coursera", "Udemy", "edX"]

YOUTUBE_SEARCH = "https://www.youtube.com/results?search_query={q}"


def is_real_url(url: Optional[str]) -> bool:
    """True for a genuine http(s) URL that isn't an example.com placeholder."""
    if not url:
        return False
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    return parsed.hostname.lower() not in PLACEHOLDER_HOSTS


def clean_course_url(url: Optional[str]) -> Optional[str]:
    """Return the URL if it's real, else None (hides example.com placeholders)."""
    return url.strip() if is_real_url(url) else None


def canonical_platform(name: Optional[str]) -> Optional[str]:
    return _BY_LOWER.get((name or "").strip().lower())


def search_url(platform: str, title: str) -> str:
    _, template = PLATFORMS[platform]
    return template.format(q=quote_plus(title))


def build_course_links(title: str, platform: Optional[str], course_url: Optional[str]) -> List[dict]:
    """Return ordered link dicts: [primary, Coursera, Udemy, edX, YouTube]."""
    links: List[dict] = []
    canon = canonical_platform(platform)

    if is_real_url(course_url):
        links.append({
            "platform": canon or platform or urlparse(course_url).hostname,
            "label": f"Open on {canon or platform or 'course site'}",
            "url": course_url.strip(),
            "kind": "direct",
            "primary": True,
        })
    elif canon:
        links.append({
            "platform": canon,
            "label": f"Find on {PLATFORMS[canon][0]}",
            "url": search_url(canon, title),
            "kind": "search",
            "primary": True,
        })

    for name in ALTERNATIVES:
        if name == canon:
            continue
        links.append({
            "platform": name,
            "label": PLATFORMS[name][0],
            "url": search_url(name, title),
            "kind": "search",
            "primary": False,
        })

    links.append({
        "platform": "YouTube",
        "label": "Free videos",
        "url": YOUTUBE_SEARCH.format(q=quote_plus(f"{title} tutorial")),
        "kind": "video",
        "primary": False,
    })
    return links
