import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import User, CourseProgress, UserActivity
from app.schemas.schemas import ProgressIn, ProgressOut, ActivityIn
from app.auth.auth import get_current_user

router = APIRouter(prefix="/api/progress", tags=["progress"])


@router.get("", response_model=list[ProgressOut])
def list_progress(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(CourseProgress).filter(CourseProgress.user_id == current_user.id).all()
    return rows


@router.post("", response_model=ProgressOut)
def upsert_progress(payload: ProgressIn, current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    row = db.query(CourseProgress).filter(
        CourseProgress.user_id == current_user.id, CourseProgress.course_id == payload.course_id
    ).first()
    if not row:
        row = CourseProgress(user_id=current_user.id, course_id=payload.course_id)
        db.add(row)

    row.status = payload.status
    row.percent_complete = payload.percent_complete
    if payload.status == "completed":
        row.completed_at = datetime.datetime.utcnow()
        db.add(UserActivity(user_id=current_user.id, activity_type="completed",
                             resource=str(payload.course_id)))
    db.commit()
    db.refresh(row)
    return row


@router.put("/{progress_id}", response_model=ProgressOut)
def update_progress(progress_id: int, payload: ProgressIn,
                     current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(CourseProgress).filter(
        CourseProgress.id == progress_id, CourseProgress.user_id == current_user.id
    ).first()
    if row:
        row.status = payload.status
        row.percent_complete = payload.percent_complete
        db.commit()
        db.refresh(row)
    return row


@router.post("/activity")
def log_activity(payload: ActivityIn, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    entry = UserActivity(user_id=current_user.id, activity_type=payload.activity_type,
                          resource=payload.resource, meta=payload.meta)
    db.add(entry)
    db.commit()
    return {"detail": "Activity logged"}
