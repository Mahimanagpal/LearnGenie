"""A SECOND, independent Postgres database for the shared-resources library.

This is a genuinely separate database (own connection, own engine, own
Base/metadata) on the same Postgres server as the main `elearning` DB -
not just separate tables. Because it's a different database, Postgres
cannot enforce a real foreign key from here back to `users` in the main
database (cross-database FKs aren't supported in Postgres). Uploader
identity is therefore stored as plain, denormalized columns
(uploaded_by_user_id/name/email) captured at upload time, and enforced
at the application layer (see app/routes/library.py), not the DB layer.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

LIBRARY_DATABASE_URL = os.getenv(
    "LIBRARY_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/elearning_library",
)

library_engine = create_engine(LIBRARY_DATABASE_URL, pool_pre_ping=True)
LibrarySessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=library_engine)
LibraryBase = declarative_base()


def get_library_db():
    db = LibrarySessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_library_db():
    """Create tables in the library database. The DATABASE ITSELF
    (`elearning_library`) must already exist on the Postgres server -
    SQLAlchemy can create tables inside a database but not the database
    itself. See README for the one-time `CREATE DATABASE` step."""
    from app.models import library_models  # noqa: F401
    LibraryBase.metadata.create_all(bind=library_engine)
