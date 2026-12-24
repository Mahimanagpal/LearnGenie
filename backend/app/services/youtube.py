"""YouTube Data API v3 wrapper.

We only ever fetch METADATA (id, title, channel, thumbnail, duration ...).
Videos are never downloaded or stored: the frontend plays them through
YouTube's own embedded player (youtube-nocookie.com/embed/<id>).

Quota notes (default free quota = 10,000 units/day):
  * search.list  = 100 units  -> expensive, so results are cached
  * videos.list  =   1 unit   -> cheap, used to add duration / view counts
Caching a query for 24h means each distinct query costs 100 units once a day.
"""
import html
import os
import re
import threading
import time
from typing import List, Optional

import requests

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"

CACHE_TTL_SECONDS = int(os.getenv("YOUTUBE_CACHE_TTL_SECONDS", "86400"))
_CACHE_MAX_ENTRIES = 500
_cache: dict = {}
_cache_lock = threading.Lock()

_PLACEHOLDER_KEYS = {"", "your_youtube_data_api_v3_key", "changeme", "your_api_key"}
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_URL_ID_RE = re.compile(
    r"(?:youtu\.be/|youtube(?:-nocookie)?\.com/(?:watch\?(?:.*&)?v=|embed/|shorts/|live/|v/))"
    r"([A-Za-z0-9_-]{11})"
)


class YouTubeError(Exception):
    """Raised for any problem talking to YouTube. `code` is machine readable."""

    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code  # not_configured | quota_exceeded | invalid_key | upstream_error
        self.detail = detail


def api_key() -> str:
    # Read at call time (not import time) so .env changes / tests take effect.
    return os.getenv("YOUTUBE_API_KEY", "").strip()


def is_configured() -> bool:
    return api_key().lower() not in _PLACEHOLDER_KEYS


def search_page_url(query: str) -> str:
    """A plain youtube.com results link - works with no API key at all."""
    from urllib.parse import quote_plus
    return f"https://www.youtube.com/results?search_query={quote_plus(query + ' tutorial')}"


def parse_video_id(url_or_id: str) -> Optional[str]:
    """Extract the 11-char video id from any common YouTube URL (or a bare id)."""
    value = (url_or_id or "").strip()
    if _ID_RE.match(value):
        return value
    m = _URL_ID_RE.search(value)
    return m.group(1) if m else None


def _parse_iso_duration(iso: str) -> int:
    m = re.match(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def _format_duration(seconds: int) -> str:
    if seconds <= 0:
        return ""
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _raise_for_response(resp: requests.Response) -> None:
    if resp.status_code == 200:
        return
    reason = ""
    try:
        errors = resp.json().get("error", {}).get("errors", [])
        reason = errors[0].get("reason", "") if errors else ""
    except ValueError:
        pass
    if reason in ("quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"):
        raise YouTubeError("quota_exceeded", "YouTube daily quota exceeded. Try again tomorrow.")
    if resp.status_code in (400, 403) or reason in ("keyInvalid", "badRequest", "accessNotConfigured"):
        raise YouTubeError(
            "invalid_key",
            "YouTube rejected the API key. Check YOUTUBE_API_KEY and that "
            "'YouTube Data API v3' is enabled for it in Google Cloud.",
        )
    raise YouTubeError("upstream_error", f"YouTube API error (HTTP {resp.status_code}).")


def _get(url: str, params: dict) -> dict:
    try:
        resp = requests.get(url, params=params, timeout=8)
    except requests.RequestException:
        raise YouTubeError("upstream_error", "Could not reach the YouTube API.")
    _raise_for_response(resp)
    return resp.json()


def _thumb(snippet: dict, video_id: str) -> str:
    thumbs = snippet.get("thumbnails", {})
    for size in ("medium", "high", "default"):
        if thumbs.get(size, {}).get("url"):
            return thumbs[size]["url"]
    return f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg"


def shape_video(video_id: str, snippet: dict, details: Optional[dict] = None) -> dict:
    details = details or {}
    seconds = _parse_iso_duration(details.get("contentDetails", {}).get("duration", ""))
    views = details.get("statistics", {}).get("viewCount")
    return {
        "video_id": video_id,
        # YouTube returns HTML entities (&amp; &#39;) in snippets - decode them.
        "title": html.unescape(snippet.get("title", "")),
        "description": html.unescape(snippet.get("description", "")),
        "channel": html.unescape(snippet.get("channelTitle", "")),
        "thumbnail": _thumb(snippet, video_id),
        "published_at": snippet.get("publishedAt"),
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "embed_url": f"https://www.youtube-nocookie.com/embed/{video_id}",
        "duration_seconds": seconds,
        "duration": _format_duration(seconds),
        "view_count": int(views) if views and str(views).isdigit() else None,
        "source": "youtube",
    }


def fetch_details(video_ids: List[str]) -> dict:
    """videos.list (1 quota unit for up to 50 ids). Returns {id: raw item}."""
    if not video_ids or not is_configured():
        return {}
    data = _get(VIDEOS_URL, {
        "part": "snippet,contentDetails,statistics",
        "id": ",".join(video_ids[:50]),
        "key": api_key(),
    })
    return {item["id"]: item for item in data.get("items", [])}


def search_videos(query: str, max_results: int = 8, duration: Optional[str] = None) -> List[dict]:
    """Search YouTube for embeddable tutorial videos. Cached per query."""
    if not is_configured():
        # No API key: fall back to the keyless search so the Video Browser still works.
        return search_videos_keyless(query, max_results=max_results)

    key = (query.strip().lower(), max_results, duration or "any")
    now = time.time()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_TTL_SECONDS:
            return hit[1]

    params = {
        "part": "snippet",
        "q": f"{query} tutorial",
        "type": "video",
        "maxResults": max_results,
        "relevanceLanguage": "en",
        "safeSearch": "strict",
        "videoEmbeddable": "true",   # only videos the owner allows to be embedded
        "videoSyndicated": "true",   # only videos playable outside youtube.com
        "key": api_key(),
    }
    if duration in ("short", "medium", "long"):
        params["videoDuration"] = duration

    data = _get(SEARCH_URL, params)
    items = [
        (it["id"]["videoId"], it.get("snippet", {}))
        for it in data.get("items", [])
        if it.get("id", {}).get("videoId")
    ]

    # Best-effort enrichment (duration, views). Never fail the search over it.
    try:
        details = fetch_details([vid for vid, _ in items])
    except YouTubeError:
        details = {}

    results = [shape_video(vid, snippet, details.get(vid)) for vid, snippet in items]

    with _cache_lock:
        if len(_cache) >= _CACHE_MAX_ENTRIES:
            _cache.pop(next(iter(_cache)))  # drop oldest
        _cache[key] = (now, results)
    return results


def _walk(node, key):
    """Yield every value stored under `key` anywhere in a nested JSON structure."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == key:
                yield v
            else:
                yield from _walk(v, key)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v, key)


def _text(obj) -> str:
    if not isinstance(obj, dict):
        return ""
    if "simpleText" in obj:
        return obj["simpleText"]
    return "".join(r.get("text", "") for r in obj.get("runs", []))


def _parse_clock(text: str) -> int:
    parts = [int(p) for p in re.findall(r"\d+", text or "")]
    seconds = 0
    for p in parts:
        seconds = seconds * 60 + p
    return seconds


def search_videos_keyless(query: str, max_results: int = 8) -> List[dict]:
    """Search without an API key by reading YouTube's public results page.

    Used automatically when YOUTUBE_API_KEY is not configured, so the Video
    Browser works out of the box. Metadata only; playback still goes through
    the official embed player. Raises YouTubeError if YouTube can't be read.
    """
    import json
    from urllib.parse import quote_plus

    key = ("keyless", query.strip().lower(), max_results)
    now = time.time()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_TTL_SECONDS:
            return hit[1]

    try:
        resp = requests.get(
            "https://www.youtube.com/results",
            params={"search_query": f"{query} tutorial", "hl": "en", "gl": "US"},
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            cookies={"CONSENT": "YES+1", "SOCS": "CAI"},
            timeout=10,
        )
    except requests.RequestException:
        raise YouTubeError("upstream_error", "Could not reach YouTube.")
    if resp.status_code != 200:
        raise YouTubeError("upstream_error", f"YouTube returned HTTP {resp.status_code}.")

    m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});</script>", resp.text, re.S)
    if not m:
        raise YouTubeError("upstream_error", "Could not read YouTube's results page.")
    try:
        data = json.loads(m.group(1))
    except ValueError:
        raise YouTubeError("upstream_error", "Could not read YouTube's results page.")

    results, seen = [], set()
    for r in _walk(data, "videoRenderer"):
        vid = r.get("videoId")
        if not vid or vid in seen or not _ID_RE.match(vid):
            continue
        if r.get("upcomingEventData") or "lengthText" not in r:
            continue  # skip live/upcoming streams - they often can't be embedded
        seen.add(vid)
        length = _text(r.get("lengthText"))
        seconds = _parse_clock(length)
        views = re.sub(r"[^\d]", "", _text(r.get("viewCountText")))
        results.append({
            "video_id": vid,
            "title": html.unescape(_text(r.get("title"))),
            "description": "",
            "channel": html.unescape(_text(r.get("ownerText"))),
            "thumbnail": f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
            "published_at": None,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "embed_url": f"https://www.youtube-nocookie.com/embed/{vid}",
            "duration_seconds": seconds,
            "duration": _format_duration(seconds),
            "view_count": int(views) if views else None,
            "source": "youtube",
        })
        if len(results) >= max_results:
            break

    if results:
        with _cache_lock:
            if len(_cache) >= _CACHE_MAX_ENTRIES:
                _cache.pop(next(iter(_cache)))
            _cache[key] = (now, results)
    return results


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()
