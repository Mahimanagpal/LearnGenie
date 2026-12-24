from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import User, UserSkill, LearningGoal, Course
from app.schemas.schemas import SkillGapOut, SkillGapItem
from app.auth.auth import get_current_user

router = APIRouter(prefix="/api/skill-gap", tags=["skill-gap"])


def _compute_gap(db: Session, user: User, goal_name: str) -> SkillGapOut:
    goal_row = db.query(LearningGoal).filter(LearningGoal.name == goal_name).first()
    if not goal_row:
        raise HTTPException(status_code=404, detail=f"No learning goal defined for '{goal_name}'")

    required = [s.strip() for s in goal_row.required_skills.split(",") if s.strip()]
    have = {row.skill.name for row in db.query(UserSkill).filter(UserSkill.user_id == user.id).all()}

    items = [SkillGapItem(skill=s, available=s in have) for s in required]
    missing = [i.skill for i in items if not i.available]
    pct = round(100 * (len(required) - len(missing)) / len(required), 1) if required else 100.0

    return SkillGapOut(goal=goal_name, items=items, missing_skills=missing, percent_ready=pct)


@router.get("", response_model=SkillGapOut)
def get_skill_gap(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not current_user.career_goal:
        raise HTTPException(status_code=400, detail="Set a career goal first (PUT /api/users/me)")
    return _compute_gap(db, current_user, current_user.career_goal)


@router.post("/analyze", response_model=SkillGapOut)
def analyze_for_goal(goal: str, current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    return _compute_gap(db, current_user, goal)
