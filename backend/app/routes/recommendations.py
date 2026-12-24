from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import Course, UserSkill, User, LearningGoal, Recommendation
from app.schemas.schemas import RecommendationOut, CourseOut
from app.auth.auth import get_current_user
from app.services.links import build_course_links, clean_course_url
from ml.recommender import Recommender

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


def _load_recommender(db: Session) -> Recommender:
    courses = db.query(Course).all()
    course_dicts = [
        {
            "id": c.id, "title": c.title, "description": c.description,
            "skills": [s.name for s in c.skills],
            "category": c.category.name if c.category else "",
            "learning_outcomes": c.learning_outcomes or "",
            "difficulty_level": c.difficulty_level, "rating": c.rating,
            "duration_hours": c.duration_hours, "platform": c.platform,
            "course_url": c.course_url,
        }
        for c in courses
    ]
    return Recommender().index_courses(course_dicts)


@router.get("", response_model=list[RecommendationOut])
def get_recommendations(top_n: int = 10, difficulty: str = None,
                         current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    recommender = _load_recommender(db)

    user_skills = [row.skill.name for row in
                   db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()]
    goal = current_user.career_goal or ""
    goal_row = db.query(LearningGoal).filter(LearningGoal.name == goal).first()
    required_skills = goal_row.required_skills.split(",") if goal_row else []

    results = recommender.recommend(
        user_skills=user_skills, interests=[], goal=goal,
        top_n=top_n, difficulty=difficulty,
    )

    out = []
    for r in results:
        course_out = CourseOut(
            id=r["id"], title=r["title"], description=r["description"],
            difficulty_level=r["difficulty_level"], duration_hours=r.get("duration_hours", 0),
            platform=r.get("platform"), course_url=clean_course_url(r.get("course_url")),
            rating=r.get("rating", 0), skills=r.get("skills", []),
            links=build_course_links(r["title"], r.get("platform"), r.get("course_url"), r.get("skills", [])),
        )
        score = r.get("score", 0.0)
        reason = Recommender.explain(r, user_skills, required_skills, goal_name=goal)
        out.append(RecommendationOut(course=course_out, score=score, reason=reason))

    return out


@router.post("/generate")
def generate_and_store(top_n: int = 10, current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    recommender = _load_recommender(db)
    user_skills = [row.skill.name for row in
                   db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()]
    results = recommender.recommend(user_skills=user_skills, interests=[],
                                     goal=current_user.career_goal or "", top_n=top_n)

    db.query(Recommendation).filter(Recommendation.user_id == current_user.id).delete()
    for r in results:
        db.add(Recommendation(user_id=current_user.id, course_id=r["id"], score=r.get("score", 0)))
    db.commit()
    return {"detail": f"Generated {len(results)} recommendations"}
