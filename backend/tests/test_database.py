from sqlalchemy import inspect

from app.database import get_engine, init_db


EXPECTED_TABLES = {
    "services",
    "experiment_sessions",
    "task_events",
}


def test_database_initialization_creates_expected_tables(tmp_path) -> None:
    database_path = tmp_path / "test_database.db"
    test_engine = get_engine(f"sqlite:///{database_path}")

    try:
        init_db(test_engine)

        inspector = inspect(test_engine)
        assert EXPECTED_TABLES.issubset(set(inspector.get_table_names()))
    finally:
        test_engine.dispose()


def test_database_initialization_is_repeatable(tmp_path) -> None:
    database_path = tmp_path / "repeatable_database.db"
    test_engine = get_engine(f"sqlite:///{database_path}")

    try:
        init_db(test_engine)
        init_db(test_engine)

        inspector = inspect(test_engine)
        actual_tables = set(inspector.get_table_names())

        assert EXPECTED_TABLES.issubset(actual_tables)
    finally:
        test_engine.dispose()