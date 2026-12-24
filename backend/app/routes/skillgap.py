import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import User, UserSkill, LearningGoal, Course, CourseProgress
from app.schemas.schemas import (SkillGapOut, SkillGapItem, SkillGrowthOut, SkillGrowthItem,
                                  GrowthPoint)
from app.auth.auth import get_current_user

router = APIRouter(prefix="/api/skill-gap", tags=["skill-gap"])


def _compute_gap(db: Session, user: User, goal_name: str) -> SkillGapOut:
    goal_row = db.query(LearningGoal).filter(LearningGoal.name == goal_name).first()
    if not goal_row:
        raise HTTPException(status_code=404, detail=f"No learning goal defined for '{goal_name}'")

    required = [s.strip() for s in goal_row.required_skills.split(",") if s.strip()]
    have = {row.skill.name for row in db.query(UserSkill).filter(UserSkill.user_id == user.id).all()}
    # Finishing a course earns its skills (same rule the roadmap already uses).
    for cp in db.query(CourseProgress).filter(CourseProgress.user_id == user.id,
                                              CourseProgress.status == "completed").all():
        have.update(s.name for s in cp.course.skills)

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


def _growth(db: Session, user: User, goal_name: str) -> SkillGrowthOut:
    gap = _compute_gap(db, user, goal_name)
    rows = db.query(CourseProgress).filter(CourseProgress.user_id == user.id).all()

    best = {}  # skill -> best in-progress percent
    for cp in rows:
        if cp.status == "completed":
            continue
        for sk in cp.course.skills:
            best[sk.name] = max(best.get(sk.name, 0.0), min(float(cp.percent_complete or 0), 99.0))

    skills = []
    for item in gap.items:
        if item.available:
            skills.append(SkillGrowthItem(skill=item.skill, progress=100.0, status="acquired"))
        else:
            pct = best.get(item.skill, 0.0)
            skills.append(SkillGrowthItem(skill=item.skill, progress=pct,
                                          status="in_progress" if pct > 0 else "missing"))
    overall = round(sum(i.progress for i in skills) / len(skills), 1) if skills else 100.0

    # Courses completed per week, last 8 weeks (oldest first).
    today = datetime.date.today()
    this_week = today - datetime.timedelta(days=today.weekday())
    weeks = [this_week - datetime.timedelta(weeks=n) for n in range(7, -1, -1)]
    counts = {w: 0 for w in weeks}
    for cp in rows:
        if cp.status == "completed" and cp.completed_at:
            d = cp.completed_at.date()
            w = d - datetime.timedelta(days=d.weekday())
            if w in counts:
                counts[w] += 1
    timeline = [GrowthPoint(label=w.strftime("%b ") + str(w.day), completed=counts[w]) for w in weeks]
    return SkillGrowthOut(goal=goal_name, skills=skills, overall_percent=overall, timeline=timeline)


@router.get("/growth", response_model=SkillGrowthOut)
def get_growth(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not current_user.career_goal:
        raise HTTPException(status_code=400, detail="Set a career goal first (PUT /api/users/me)")
    return _growth(db, current_user, current_user.career_goal)
