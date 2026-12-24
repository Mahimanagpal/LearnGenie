from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime


# ---------- Auth ----------
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    career_goal: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    career_goal: Optional[str] = None

    class Config:
        from_attributes = True


# ---------- Skills ----------
class UserSkillIn(BaseModel):
    skill_name: str
    level: str = "Beginner"
    years: Optional[float] = None


class UserSkillOut(BaseModel):
    skill_name: str
    level: str

    class Config:
        from_attributes = True


# ---------- Courses ----------
class CourseLink(BaseModel):
    platform: str
    label: str
    url: str
    kind: str  # direct | search | video | recommended
    primary: bool = False
    resource_type: Optional[str] = None  # course | video | docs | article (recommended only)


class CourseOut(BaseModel):
    id: int
    title: str
    description: str
    difficulty_level: str
    duration_hours: float
    platform: Optional[str]
    course_url: Optional[str]
    rating: float
    skills: List[str] = []
    links: List[CourseLink] = []
    category_name: Optional[str] = None

    class Config:
        from_attributes = True


class CourseCreate(BaseModel):
    title: str
    description: str
    category_name: str
    difficulty_level: str = "Beginner"
    duration_hours: float = 0
    platform: Optional[str] = None
    course_url: Optional[str] = None
    skills: List[str] = []
    prerequisite_titles: List[str] = []


# ---------- Recommendations ----------
class RecommendationOut(BaseModel):
    course: CourseOut
    score: float
    reason: str


# ---------- Skill gap ----------
class SkillGapItem(BaseModel):
    skill: str
    available: bool


class SkillGapOut(BaseModel):
    goal: str
    items: List[SkillGapItem]
    missing_skills: List[str]
    percent_ready: float


class SkillGrowthItem(BaseModel):
    skill: str
    progress: float  # 0-100: 100 = acquired / course completed, else best in-progress percent
    status: str      # acquired | in_progress | missing


class GrowthPoint(BaseModel):
    label: str       # week start, e.g. "Oct 12"
    completed: int   # courses completed that week


class SkillGrowthOut(BaseModel):
    goal: str
    skills: List[SkillGrowthItem]
    overall_percent: float
    timeline: List[GrowthPoint]


# ---------- Roadmap ----------
class RoadmapPhase(BaseModel):
    phase: int
    skill: str
    status: str  # completed | in_progress | locked
    suggested_courses: List[CourseOut] = []


class RoadmapOut(BaseModel):
    goal: str
    phases: List[RoadmapPhase]


# ---------- Progress ----------
class ProgressIn(BaseModel):
    course_id: int
    status: str = "in_progress"
    percent_complete: float = 0


class ProgressOut(BaseModel):
    course_id: int
    status: str
    percent_complete: float
    started_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


# ---------- Activity ----------
class ActivityIn(BaseModel):
    activity_type: str
    resource: Optional[str] = None
    meta: Optional[str] = None


# ---------- Curated videos ----------
class CuratedVideoIn(BaseModel):
    url: str  # any YouTube URL or a bare 11-char video id
    skill: str
    title: Optional[str] = None    # auto-filled from YouTube if an API key is set
    channel: Optional[str] = None


class CuratedVideoOut(BaseModel):
    id: int
    video_id: str
    title: str
    channel: Optional[str] = None
    skill: str


# ---------- Shared resource library ----------
class SharedResourceOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    skill: Optional[str] = None
    original_filename: str
    size_bytes: int
    uploaded_by_user_id: int
    uploaded_by_name: Optional[str] = None
    uploaded_at: datetime
    download_count: int

    class Config:
        from_attributes = True
