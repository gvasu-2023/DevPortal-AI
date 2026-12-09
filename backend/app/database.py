from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = "sqlite:///./devportal.db"


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""


def get_engine(database_url: str = DATABASE_URL) -> Engine:
    """Create a SQLAlchemy engine for the configured database."""
    connect_args = (
        {"check_same_thread": False}
        if database_url.startswith("sqlite")
        else {}
    )

    return create_engine(
        database_url,
        connect_args=connect_args,
    )


engine = get_engine()

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Provide a database session and close it after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine: Engine | None = None) -> None:
    """Create all registered database tables if they do not exist."""
    # Import models so their tables are registered with Base.metadata.
    from app import models  # noqa: F401

    database_engine = target_engine or engine
    Base.metadata.create_all(bind=database_engine)