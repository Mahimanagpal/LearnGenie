import datetime
from sqlalchemy import (
    Column, Integer, String, Text, Float, ForeignKey, DateTime, Boolean, Table
)
from sqlalchemy.orm import relationship
from app.database.db import Base

# ---- association tables ----
course_skills = Table(
    "course_skills", Base.metadata,
    Column("course_id", Integer, ForeignKey("courses.id"), primary_key=True),
    Column("skill_id", Integer, ForeignKey("skills.id"), primary_key=True),
)

course_prerequisites = Table(
    "course_prerequisites", Base.metadata,
    Column("course_id", Integer, ForeignKey("courses.id"), primary_key=True),
    Column("prerequisite_id", Integer, ForeignKey("courses.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="student")  # student | admin
    education = Column(String(200), nullable=True)
    experience_level = Column(String(50), nullable=True)
    career_goal = Column(String(120), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    skills = relationship("UserSkill", back_populates="user", cascade="all, delete-orphan")
    progress = relationship("CourseProgress", back_populates="user", cascade="all, delete-orphan")
    activity = relationship("UserActivity", back_populates="user", cascade="all, delete-orphan")


class Skill(Base):
    __tablename__ = "skills"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    category = Column(String(100), nullable=True)


class UserSkill(Base):
    __tablename__ = "user_skills"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    skill_id = Column(Integer, ForeignKey("skills.id"))
    level = Column(String(20), default="Beginner")  # Beginner/Intermediate/Advanced
    years = Column(Float, nullable=True)

    user = relationship("User", back_populates="skills")
    skill = relationship("Skill")


class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False)


class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"))
    sub_category = Column(String(120), nullable=True)
    difficulty_level = Column(String(20), default="Beginner")
    duration_hours = Column(Float, default=0)
    platform = Column(String(80), nullable=True)
    course_url = Column(String(500), nullable=True)
    rating = Column(Float, default=0)
    learning_outcomes = Column(Text, nullable=True)
    instructor = Column(String(120), nullable=True)
    language = Column(String(40), default="English")

    category = relationship("Category")
    skills = relationship("Skill", secondary=course_skills)
    prerequisites = relationship(
        "Course",
        secondary=course_prerequisites,
        primaryjoin=id == course_prerequisites.c.course_id,
        secondaryjoin=id == course_prerequisites.c.prerequisite_id,
    )


class LearningGoal(Base):
    __tablename__ = "learning_goals"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False)
    required_skills = Column(Text, nullable=False)  # comma-separated skill names


class CourseProgress(Base):
    __tablename__ = "course_progress"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    status = Column(String(20), default="in_progress")  # started/in_progress/completed
    percent_complete = Column(Float, default=0)
    started_at = Column(DateTime, default=datetime.datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="progress")
    course = relationship("Course")


class UserActivity(Base):
    __tablename__ = "user_activity"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    activity_type = Column(String(50))  # viewed/searched/watched/completed/clicked/rated
    resource = Column(String(255), nullable=True)
    meta = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="activity")


class Rating(Base):
    __tablename__ = "ratings"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    stars = Column(Integer)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class Recommendation(Base):
    __tablename__ = "recommendations"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    score = Column(Float)
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)


class CuratedVideo(Base):
    """An admin-picked YouTube video for a skill/topic.

    Only the YouTube video id + display metadata is stored - never the video
    itself. Curated videos are shown first and keep working even when the
    YouTube API key is missing or the daily quota is used up.
    """
    __tablename__ = "curated_videos"
    id = Column(Integer, primary_key=True, index=True)
    youtube_id = Column(String(20), unique=True, nullable=False)
    title = Column(String(255), nullable=False)
    channel = Column(String(120), nullable=True)
    skill = Column(String(100), index=True, nullable=False)
    added_at = Column(DateTime, default=datetime.datetime.utcnow)
