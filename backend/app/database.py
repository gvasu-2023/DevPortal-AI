from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = "sqlite:///./devportal.db"

FTS5_TABLE_NAME = "rag_chunks_fts"


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""


def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Enforce foreign-key constraints on every SQLite connection."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def get_engine(database_url: str = DATABASE_URL) -> Engine:
    """Create a SQLAlchemy engine for the configured database."""
    is_sqlite = database_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}

    new_engine = create_engine(
        database_url,
        connect_args=connect_args,
    )

    if is_sqlite:
        event.listen(new_engine, "connect", _enable_sqlite_foreign_keys)

    return new_engine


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


def init_fts5(target_engine: Engine) -> None:
    """Create the SQLite FTS5 virtual table idempotently."""
    if not target_engine.url.get_backend_name().startswith("sqlite"):
        return

    with target_engine.begin() as connection:
        connection.execute(
            text(
                f"""
                CREATE VIRTUAL TABLE IF NOT EXISTS {FTS5_TABLE_NAME}
                USING fts5(
                    chunk_id UNINDEXED,
                    doc_id UNINDEXED,
                    title,
                    section_path,
                    text,
                    tokenize='unicode61'
                )
                """
            )
        )


def init_db(target_engine: Engine | None = None) -> None:
    """Create all registered database tables and FTS5 index if missing."""
    # Import models so their tables are registered with Base.metadata.
    from app import models  # noqa: F401
    from app import rag_models  # noqa: F401

    database_engine = target_engine or engine
    Base.metadata.create_all(bind=database_engine)
    init_fts5(database_engine)