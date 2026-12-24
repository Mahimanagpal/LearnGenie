from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import User, Course, CourseProgress, Recommendation, UserActivity
from app.auth.auth import require_admin
from algorithms.hashmap import build_user_index
from algorithms.interaction_matrix import InteractionMatrix

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats")
def dashboard_stats(db: Session = Depends(get_db), _=Depends(require_admin)):
    return {
        "total_users": db.query(User).count(),
        "total_courses": db.query(Course).count(),
        "recommendations_generated": db.query(Recommendation).count(),
        "completed_courses": db.query(CourseProgress).filter(
            CourseProgress.status == "completed").count(),
    }


@router.get("/users")
def list_users(db: Session = Depends(get_db), _=Depends(require_admin)):
    return [{"id": u.id, "name": u.name, "email": u.email, "role": u.role}
            for u in db.query(User).all()]


@router.get("/activity-logs")
def activity_logs(limit: int = 100, db: Session = Depends(get_db), _=Depends(require_admin)):
    rows = db.query(UserActivity).order_by(UserActivity.timestamp.desc()).limit(limit).all()

    # Build an in-memory hash index of users ONCE, so each log line resolves
    # its user's name/email via an O(1) lookup instead of one query per row.
    users = [{"id": u.id, "name": u.name, "email": u.email} for u in db.query(User).all()]
    user_index = build_user_index(users)

    result = []
    for r in rows:
        user = user_index.get_by_id(r.user_id)
        result.append({
            "user_id": r.user_id,
            "user_name": user["name"] if user else None,
            "user_email": user["email"] if user else None,
            "type": r.activity_type,
            "resource": r.resource,
            "timestamp": r.timestamp.isoformat(),
        })
    return result


@router.get("/analytics/most-active-users")
def most_active_users(top_n: int = 10, db: Session = Depends(get_db), _=Depends(require_admin)):
    """Ranks learners by engagement using a sparse user-course interaction
    matrix (Big Data / matrix concept from the synopsis), built from each
    user's course progress records (started=1, in_progress=2, completed=3)."""
    strength_by_status = {"started": 1.0, "in_progress": 2.0, "completed": 3.0}

    n_users = db.query(User).count() or 1
    n_courses = db.query(Course).count() or 1
    matrix = InteractionMatrix(n_users, n_courses)
    for p in db.query(CourseProgress).all():
        strength = strength_by_status.get(p.status, 1.0)
        matrix.record(p.user_id, p.course_id, strength)

    users = [{"id": u.id, "name": u.name, "email": u.email} for u in db.query(User).all()]
    user_index = build_user_index(users)

    result = []
    for user_id, engagement_score in matrix.most_active_users(n=top_n):
        user = user_index.get_by_id(user_id)
        result.append({
            "user_id": user_id,
            "name": user["name"] if user else None,
            "email": user["email"] if user else None,
            "engagement_score": engagement_score,
        })
    return result
