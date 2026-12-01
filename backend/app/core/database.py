"""SQLAlchemy database engine and session management."""

from __future__ import annotations

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Declarative base for all ORM entities."""


def build_engine(database_url: str):
    """Create SQLAlchemy engine with SQLite check_same_thread disabled when needed."""
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args, future=True)


def build_session_factory(engine):
    """Create a sessionmaker bound to the given engine."""
    return sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)


def init_db(engine) -> None:
    """Create all ORM tables."""
    from backend.app.models import entities  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db(request: Request):
    """FastAPI dependency yielding a database session from app state."""
    session_factory = request.app.state.session_factory
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
