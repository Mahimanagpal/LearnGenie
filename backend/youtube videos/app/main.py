from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.db import init_db
from app.routes import meta
from app.routes import (
    auth_routes, users, courses, recommendations, skillgap, roadmap, progress, videos, admin,
)

app = FastAPI(
    title="Cloud-Based AI E-Learning Recommendation System",
    description="Content-based (TF-IDF + cosine similarity) course & video recommender, "
                "skill-gap analysis, and prerequisite-based learning roadmaps.",
    version="1.0.0",
)

# CORS: adjust allow_origins for your deployed frontend domain
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production, e.g. ["https://your-frontend.app"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(users.router)
app.include_router(courses.router)
app.include_router(recommendations.router)
app.include_router(skillgap.router)
app.include_router(roadmap.router)
app.include_router(progress.router)
app.include_router(videos.router)
app.include_router(admin.router)
app.include_router(meta.router)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def root():
    return {"status": "ok", "service": "e-learning-recommender-api"}


@app.get("/health")
def health():
    return {"status": "healthy"}
