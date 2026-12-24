import re
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth.auth import require_admin
from app.database.db import get_db
from app.models.models import CuratedVideo
from app.schemas.schemas import CuratedVideoIn, CuratedVideoOut
from app.services import youtube

router = APIRouter(prefix="/api/videos", tags=["videos"])


def _curated_to_video(row: CuratedVideo) -> dict:
    vid = row.youtube_id
    return {
        "video_id": vid,
        "title": row.title,
        "description": "",
        "channel": row.channel or "",
        "thumbnail": f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
        "published_at": None,
        "url": f"https://www.youtube.com/watch?v={vid}",
        "embed_url": f"https://www.youtube-nocookie.com/embed/{vid}",
        "duration_seconds": 0,
        "duration": "",
        "view_count": None,
        "source": "curated",
    }


# Search words that should find videos curated under a different skill name.
_ALIASES = {
    "html": "html/css", "css": "html/css", "html5": "html/css", "css3": "html/css",
    "js": "javascript", "node": "node.js", "nodejs": "node.js", "vue": "vue.js",
    "ml": "machine learning", "dsa": "dsa", "k8s": "kubernetes",
}


def _matching_curated(db: Session, q: str) -> List[CuratedVideo]:
    """Curated rows whose skill matches the query either way round, so
    q='Python Basics' still finds videos curated under skill 'Python'.
    Also matches aliases (q='html' finds skill 'HTML/CSS') and individual
    parts of compound skills ('HTML/CSS' -> 'html', 'css')."""
    needle = q.strip().lower()
    needles = {needle, _ALIASES.get(needle, needle)}
    words = {w for w in re.split(r"[\s,;/]+", needle) if w}
    needles |= {_ALIASES[w] for w in words if w in _ALIASES}

    def matches(skill: str) -> bool:
        skill = skill.lower()
        parts = {p for p in re.split(r"[\s,;/]+", skill) if p}
        for n in needles:
            if n in skill or skill in n:
                return True
        return bool(words & parts)

    return [
        row for row in db.query(CuratedVideo).order_by(CuratedVideo.added_at.desc()).all()
        if matches(row.skill)
    ]


@router.get("/search")
def search_videos(
    q: str = Query(..., min_length=1, description="Search term, e.g. a skill or course topic"),
    max_results: int = Query(8, ge=1, le=20),
    duration: Optional[Literal["short", "medium", "long"]] = Query(
        None, description="Optional YouTube duration filter"),
    db: Session = Depends(get_db),
):
    """Find existing YouTube tutorials for a topic.

    Admin-curated videos come first, then live YouTube results (cached 24h,
    embeddable videos only). Metadata only - nothing is downloaded or stored.
    If YouTube is unavailable (no key / quota used up) this still returns 200
    with whatever curated videos exist, plus `error` and `fallback_url` so the
    UI can show a "search on YouTube" link instead of a dead end.
    """
    curated = [_curated_to_video(r) for r in _matching_curated(db, q)][:max_results]
    results = list(curated)
    response = {"query": q, "results": results}

    try:
        live = youtube.search_videos(q, max_results=max_results, duration=duration)
    except youtube.YouTubeError as e:
        response["error"] = e.code
        response["detail"] = e.detail
        response["fallback_url"] = youtube.search_page_url(q)
        return response

    seen = {v["video_id"] for v in results}
    for v in live:
        if v["video_id"] not in seen and len(results) < max_results:
            results.append(v)
            seen.add(v["video_id"])

    if not results:
        response["detail"] = "No results found"
        response["fallback_url"] = youtube.search_page_url(q)
    return response


# ---------------- curated videos (admin) ----------------

@router.get("/curated", response_model=List[CuratedVideoOut])
def list_curated(skill: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(CuratedVideo)
    if skill:
        query = query.filter(CuratedVideo.skill.ilike(skill))
    return [
        CuratedVideoOut(id=r.id, video_id=r.youtube_id, title=r.title,
                        channel=r.channel, skill=r.skill)
        for r in query.order_by(CuratedVideo.added_at.desc()).all()
    ]


@router.post("/curated", response_model=CuratedVideoOut)
def add_curated(payload: CuratedVideoIn, db: Session = Depends(get_db), _=Depends(require_admin)):
    """Attach an existing YouTube video to a skill. Paste any YouTube URL.
    Title/channel are fetched from YouTube when an API key is configured;
    otherwise pass `title` yourself."""
    video_id = youtube.parse_video_id(payload.url)
    if not video_id:
        raise HTTPException(status_code=400, detail="That doesn't look like a YouTube URL or video id")
    if db.query(CuratedVideo).filter(CuratedVideo.youtube_id == video_id).first():
        raise HTTPException(status_code=400, detail="That video is already curated")

    title, channel = payload.title, payload.channel
    if not title:
        try:
            item = youtube.fetch_details([video_id]).get(video_id)
        except youtube.YouTubeError as e:
            raise HTTPException(status_code=502, detail=e.detail)
        if item:
            snippet = youtube.shape_video(video_id, item.get("snippet", {}), item)
            title, channel = snippet["title"], channel or snippet["channel"]
        if not title:
            raise HTTPException(
                status_code=400,
                detail="Couldn't look up the title automatically - please provide `title`.",
            )

    row = CuratedVideo(youtube_id=video_id, title=title[:255], channel=(channel or "")[:120] or None,
                       skill=payload.skill.strip())
    db.add(row)
    db.commit()
    db.refresh(row)
    return CuratedVideoOut(id=row.id, video_id=row.youtube_id, title=row.title,
                           channel=row.channel, skill=row.skill)


@router.delete("/curated/{curated_id}")
def delete_curated(curated_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    row = db.query(CuratedVideo).filter(CuratedVideo.id == curated_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Curated video not found")
    db.delete(row)
    db.commit()
    return {"detail": "Removed"}
