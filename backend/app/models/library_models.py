import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, BigInteger

from app.database.library_db import LibraryBase


class SharedResource(LibraryBase):
    """One uploaded PDF. Lives in the separate `elearning_library` database.

    uploaded_by_* is denormalized (copied from the main DB's User at
    upload time) rather than a foreign key, because a real FK across two
    separate Postgres databases isn't possible. See library_db.py.
    """
    __tablename__ = "shared_resources"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    skill = Column(String(100), nullable=True, index=True)

    # Stored on local disk as <uuid>.pdf; original_filename is what the
    # user sees/downloads as.
    stored_filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    size_bytes = Column(BigInteger, nullable=False)

    uploaded_by_user_id = Column(Integer, nullable=False, index=True)
    uploaded_by_name = Column(String(120), nullable=True)
    uploaded_by_email = Column(String(255), nullable=True)

    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)
    download_count = Column(Integer, default=0, nullable=False)
