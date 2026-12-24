from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import User, Skill, UserSkill
from app.schemas.schemas import UserOut, UserSkillIn, UserSkillOut
from app.auth.auth import get_current_user

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserOut)
def update_me(name: str = None, career_goal: str = None,
              current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if name:
        current_user.name = name
    if career_goal:
        current_user.career_goal = career_goal
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/skills", response_model=list[UserSkillOut])
def list_my_skills(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    return [UserSkillOut(skill_name=r.skill.name, level=r.level) for r in rows]


@router.post("/skills", response_model=UserSkillOut)
def add_skill(payload: UserSkillIn, current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    skill = db.query(Skill).filter(Skill.name == payload.skill_name).first()
    if not skill:
        skill = Skill(name=payload.skill_name)
        db.add(skill)
        db.commit()
        db.refresh(skill)

    existing = db.query(UserSkill).filter(
        UserSkill.user_id == current_user.id, UserSkill.skill_id == skill.id
    ).first()
    if existing:
        existing.level = payload.level
        existing.years = payload.years
    else:
        existing = UserSkill(user_id=current_user.id, skill_id=skill.id,
                              level=payload.level, years=payload.years)
        db.add(existing)
    db.commit()
    return UserSkillOut(skill_name=skill.name, level=payload.level)


@router.put("/skills/{skill_id}", response_model=UserSkillOut)
def update_skill(skill_id: int, level: str, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    row = db.query(UserSkill).filter(
        UserSkill.user_id == current_user.id, UserSkill.skill_id == skill_id
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Skill not found for this user")
    row.level = level
    db.commit()
    return UserSkillOut(skill_name=row.skill.name, level=row.level)
