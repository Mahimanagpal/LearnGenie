"""Shared pytest fixtures for the API test suite.

Tests run against an isolated in-memory SQLite database, NOT your real
Postgres database — running the tests never touches or resets your dev
data. This is done by overriding the app's `get_db` dependency; the
app's real startup event (which connects to Postgres) is never triggered
because we use TestClient without a `with` block.
"""
import os
import tempfile
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET", "test_secret_for_pytest_only")
# Must be set BEFORE app.routes.library is imported (it reads this at import
# time) so uploaded test PDFs land in a throwaway temp dir, never your real
# library_storage/ folder.
os.environ.setdefault("LIBRARY_STORAGE_PATH", tempfile.mkdtemp(prefix="library_test_"))

from app.database.db import Base, get_db  # noqa: E402
from app.database.library_db import LibraryBase, get_library_db  # noqa: E402
from app.models import models  # noqa: E402,F401  (registers all tables on Base.metadata)
from app.models import library_models  # noqa: E402,F401
from app.models.models import LearningGoal  # noqa: E402
from app.main import app  # noqa: E402
from seed import LEARNING_GOALS  # noqa: E402  (backend/ is on sys.path via pytest.ini)

TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,  # keeps one shared in-memory DB for the whole test session
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_get_db

# A second, separate in-memory SQLite DB stands in for the real, separate
# elearning_library Postgres database - same isolation principle as above.
library_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
LibraryTestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=library_engine)


def _override_get_library_db():
    db = LibraryTestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_library_db] = _override_get_library_db


@pytest.fixture(scope="session", autouse=True)
def _setup_database():
    Base.metadata.create_all(bind=engine)
    LibraryBase.metadata.create_all(bind=library_engine)

    # Seed the same learning goals seed.py seeds in the real dev DB, so
    # tests for /api/goals, skill-gap, and roadmap have real goals to use.
    session = TestingSessionLocal()
    for name, skills in LEARNING_GOALS.items():
        session.add(LearningGoal(name=name, required_skills=skills))
    session.commit()
    session.close()

    yield
    Base.metadata.drop_all(bind=engine)
    LibraryBase.metadata.drop_all(bind=library_engine)


@pytest.fixture
def client():
    # No `with` block on purpose: this skips the app's real @app.on_event("startup"),
    # which would otherwise try to connect to your actual Postgres database.
    return TestClient(app)


@pytest.fixture
def db_session():
    session = TestingSessionLocal()
    yield session
    session.close()


@pytest.fixture
def library_db_session():
    session = LibraryTestingSessionLocal()
    yield session
    session.close()
