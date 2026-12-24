from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database.db import get_db
from app.models.models import Course, Category, Skill
from app.schemas.schemas import CourseOut, CourseCreate
from app.auth.auth import require_admin
from app.services.links import build_course_links, clean_course_url

router = APIRouter(prefix="/api/courses", tags=["courses"])


def _to_out(c: Course) -> CourseOut:
    return CourseOut(
        id=c.id, title=c.title, description=c.description,
        difficulty_level=c.difficulty_level, duration_hours=c.duration_hours,
        platform=c.platform, course_url=clean_course_url(c.course_url), rating=c.rating,
        skills=[s.name for s in c.skills],
        links=build_course_links(c.title, c.platform, c.course_url, [s.name for s in c.skills]),
        category_name=c.category.name if c.category else None,
    )


def _get_or_create_category(db: Session, name: str) -> Category:
    category = db.query(Category).filter(Category.name == name).first()
    if not category:
        category = Category(name=name)
        db.add(category)
        db.commit()
        db.refresh(category)
    return category


def _get_or_create_skills(db: Session, names: list[str]) -> list[Skill]:
    skills = []
    for name in names:
        s = db.query(Skill).filter(Skill.name == name).first()
        if not s:
            s = Skill(name=name)
            db.add(s)
            db.commit()
            db.refresh(s)
        skills.append(s)
    return skills


@router.get("", response_model=list[CourseOut])
def list_courses(
    q: str = Query(None, description="Search by title/skill/category/instructor"),
    difficulty: str = None,
    category: str = None,
    db: Session = Depends(get_db),
):
    query = db.query(Course)
    if difficulty:
        query = query.filter(Course.difficulty_level == difficulty)
    if category:
        query = query.join(Category).filter(Category.name == category)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Course.title.ilike(like), Course.description.ilike(like),
                                  Course.instructor.ilike(like),
                                  Course.skills.any(Skill.name.ilike(like))))
    return [_to_out(c) for c in query.limit(200).all()]


@router.get("/{course_id}", response_model=CourseOut)
def get_course(course_id: int, db: Session = Depends(get_db)):
    c = db.query(Course).filter(Course.id == course_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Course not found")
    return _to_out(c)


@router.post("", response_model=CourseOut)
def create_course(payload: CourseCreate, db: Session = Depends(get_db), _=Depends(require_admin)):
    category = _get_or_create_category(db, payload.category_name)
    skills = _get_or_create_skills(db, payload.skills)

    course = Course(
        title=payload.title, description=payload.description, category_id=category.id,
        difficulty_level=payload.difficulty_level, duration_hours=payload.duration_hours,
        platform=payload.platform, course_url=payload.course_url, skills=skills,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return _to_out(course)


@router.put("/{course_id}", response_model=CourseOut)
def update_course(course_id: int, payload: CourseCreate, db: Session = Depends(get_db),
                   _=Depends(require_admin)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    course.title = payload.title
    course.description = payload.description
    course.difficulty_level = payload.difficulty_level
    course.duration_hours = payload.duration_hours
    course.platform = payload.platform
    course.course_url = payload.course_url
    if payload.category_name:
        course.category = _get_or_create_category(db, payload.category_name)
    if payload.skills:
        course.skills = _get_or_create_skills(db, payload.skills)
    db.commit()
    db.refresh(course)
    return _to_out(course)


@router.delete("/{course_id}")
def delete_course(course_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    db.delete(course)
    db.commit()
    return {"detail": "Course deleted"}
