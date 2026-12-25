import os
import sys

# Make `ml` and `algorithms` (siblings of backend/, under proj/) importable
# no matter where this process is started from, so PYTHONPATH never needs to
# be set by hand before running uvicorn. Must run before any app.routes.*
# import below, since routes.recommendations imports ml.recommender and
# routes.roadmap imports algorithms.hashmap.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.db import init_db
from app.database.library_db import init_library_db
from app.routes import meta
from app.routes import (
    auth_routes, users, courses, recommendations, skillgap, roadmap, progress, videos, admin,
    library,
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
    allow_origins=["http://localhost:5173", "https://learngenie-website.onrender.com"],  # tighten in production, e.g. ["https://your-frontend.app"]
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
app.include_router(library.router)


@app.on_event("startup")
def on_startup():
    init_db()
    init_library_db()


@app.get("/")
def root():
    return {"status": "ok", "service": "e-learning-recommender-api"}


@app.get("/health")
def health():
    return {"status": "healthy"}
