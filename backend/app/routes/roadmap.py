from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import User, UserSkill, LearningGoal, Course, CourseProgress
from app.schemas.schemas import RoadmapOut, RoadmapPhase, CourseOut
from app.auth.auth import get_current_user
from app.services.links import build_course_links, clean_course_url
from algorithms.graph import Graph
from algorithms.hashmap import build_skill_to_courses_index

router = APIRouter(prefix="/api/roadmap", tags=["roadmap"])


def _build_prereq_graph(db: Session) -> Graph:
    g = Graph()
    for course in db.query(Course).all():
        for skill in course.skills:
            g.add_node(skill.name)
        # naive skill-level prerequisite edges derived from course prerequisites
        for prereq_course in course.prerequisites:
            for p_skill in prereq_course.skills:
                for skill in course.skills:
                    if p_skill.name != skill.name:
                        g.add_edge(p_skill.name, skill.name)
    return g


@router.get("", response_model=RoadmapOut)
def get_roadmap(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not current_user.career_goal:
        raise HTTPException(status_code=400, detail="Set a career goal first")

    goal_row = db.query(LearningGoal).filter(LearningGoal.name == current_user.career_goal).first()
    if not goal_row:
        raise HTTPException(status_code=404, detail="No learning goal defined")
    required = [s.strip() for s in goal_row.required_skills.split(",") if s.strip()]

    have = {row.skill.name for row in db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()}
    completed_courses = db.query(CourseProgress).filter(
        CourseProgress.user_id == current_user.id, CourseProgress.status == "completed"
    ).all()
    for cp in completed_courses:
        have.update(s.name for s in cp.course.skills)

    graph = _build_prereq_graph(db)
    try:
        ordered = graph.roadmap_for_goal(required)
        # include any required skills the graph didn't know about, in original order
        ordered += [s for s in required if s not in ordered]
    except ValueError:
        ordered = required  # fallback: no valid topo order (cycle) -> use declared order

    # Build the skill -> courses hash index ONCE, instead of re-querying and
    # re-scanning every course for every phase in the loop below.
    all_courses = db.query(Course).all()
    course_dicts = [
        {
            "id": c.id, "title": c.title, "description": c.description,
            "difficulty_level": c.difficulty_level, "duration_hours": c.duration_hours,
            "platform": c.platform, "course_url": c.course_url, "rating": c.rating,
            "skills": [s.name for s in c.skills],
        }
        for c in all_courses
    ]
    skill_course_index = build_skill_to_courses_index(course_dicts)

    phases = []
    prev_done = True
    for i, skill in enumerate(ordered, start=1):
        done = skill in have
        status = "completed" if done else ("in_progress" if prev_done else "locked")
        courses_for_skill = skill_course_index.get(skill, [])[:3]
        phases.append(RoadmapPhase(
            phase=i, skill=skill, status=status,
            suggested_courses=[
                CourseOut(id=c["id"], title=c["title"], description=c["description"],
                          difficulty_level=c["difficulty_level"], duration_hours=c["duration_hours"],
                          platform=c["platform"], course_url=clean_course_url(c["course_url"]),
                          rating=c["rating"], skills=c["skills"],
                          links=build_course_links(c["title"], c["platform"], c["course_url"], c["skills"]))
                for c in courses_for_skill
            ] if not done else [],
        ))
        prev_done = done or prev_done

    return RoadmapOut(goal=current_user.career_goal, phases=phases)
