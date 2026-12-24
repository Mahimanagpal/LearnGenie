"""Small read-only endpoints the frontend needs to build its onboarding
and profile-editing UI: the list of career goals and the list of known
skills, both sourced from the real database rather than hardcoded."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List

from app.database.db import get_db
from app.models.models import LearningGoal, Skill

router = APIRouter(prefix="/api", tags=["meta"])


class GoalOut(BaseModel):
    name: str
    required_skills: List[str]


@router.get("/goals", response_model=List[GoalOut])
def list_goals(db: Session = Depends(get_db)):
    goals = db.query(LearningGoal).all()
    return [
        GoalOut(name=g.name, required_skills=[s.strip() for s in g.required_skills.split(",") if s.strip()])
        for g in goals
    ]


@router.get("/skills", response_model=List[str])
def list_skills(db: Session = Depends(get_db)):
    skills = db.query(Skill).order_by(Skill.name).all()
    return [s.name for s in skills]
