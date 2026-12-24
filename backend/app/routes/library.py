"""Shared PDF resource library.

Files are stored on local disk (never as DB blobs - this DB only holds
metadata). Metadata lives in a SEPARATE Postgres database
(`elearning_library`, see app/database/library_db.py) from the main app.

Upload is streamed to disk in fixed-size chunks so a 500MB file is never
held in memory at once, and is rejected (with the partial file deleted)
the moment it would exceed the configured limit.
"""
import os
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth.auth import get_current_user
from app.database.library_db import get_library_db
from app.models.library_models import SharedResource
from app.models.models import User
from app.schemas.schemas import SharedResourceOut

router = APIRouter(prefix="/api/library", tags=["library"])

# Resolves to proj/library_storage/ by default (sibling of backend/, data/, etc.)
STORAGE_DIR = os.getenv(
    "LIBRARY_STORAGE_PATH",
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "library_storage"),
)
os.makedirs(STORAGE_DIR, exist_ok=True)

MAX_UPLOAD_MB = int(os.getenv("LIBRARY_MAX_UPLOAD_MB", "500"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
CHUNK_SIZE = 1024 * 1024  # stream 1MB at a time


@router.get("", response_model=list[SharedResourceOut])
def list_resources(
    q: str = Query(None, description="Search by title/description"),
    skill: str = Query(None),
    db: Session = Depends(get_library_db),
):
    query = db.query(SharedResource)
    if skill:
        query = query.filter(SharedResource.skill.ilike(skill))
    if q:
        like = f"%{q}%"
        query = query.filter(or_(SharedResource.title.ilike(like), SharedResource.description.ilike(like)))
    return query.order_by(SharedResource.uploaded_at.desc()).all()


@router.post("/upload", response_model=SharedResourceOut)
async def upload_resource(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(None),
    skill: str = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_library_db),
):
    is_pdf = (file.content_type == "application/pdf") or file.filename.lower().endswith(".pdf")
    if not is_pdf:
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    stored_filename = f"{uuid.uuid4().hex}.pdf"
    dest_path = os.path.join(STORAGE_DIR, stored_filename)

    size = 0
    try:
        with open(dest_path, "wb") as out:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds the {MAX_UPLOAD_MB}MB limit",
                    )
                out.write(chunk)
    except HTTPException:
        if os.path.exists(dest_path):
            os.remove(dest_path)
        raise
    except Exception:
        if os.path.exists(dest_path):
            os.remove(dest_path)
        raise HTTPException(status_code=500, detail="Upload failed")

    if size == 0:
        os.remove(dest_path)
        raise HTTPException(status_code=400, detail="Empty file")

    row = SharedResource(
        title=title.strip(),
        description=(description or "").strip() or None,
        skill=(skill or "").strip() or None,
        stored_filename=stored_filename,
        original_filename=file.filename,
        size_bytes=size,
        uploaded_by_user_id=current_user.id,
        uploaded_by_name=current_user.name,
        uploaded_by_email=current_user.email,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/{resource_id}/download")
def download_resource(resource_id: int, db: Session = Depends(get_library_db)):
    row = db.query(SharedResource).filter(SharedResource.id == resource_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Resource not found")

    path = os.path.join(STORAGE_DIR, row.stored_filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File missing on server")

    row.download_count = (row.download_count or 0) + 1
    db.commit()
    return FileResponse(path, media_type="application/pdf", filename=row.original_filename)


@router.delete("/{resource_id}")
def delete_resource(
    resource_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_library_db),
):
    row = db.query(SharedResource).filter(SharedResource.id == resource_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Resource not found")
    if row.uploaded_by_user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the uploader or an admin can delete this")

    path = os.path.join(STORAGE_DIR, row.stored_filename)
    if os.path.exists(path):
        os.remove(path)
    db.delete(row)
    db.commit()
    return {"detail": "Deleted"}
