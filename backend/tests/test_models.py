import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_engine, init_db
from app.models import ExperimentSession, Service, TaskEvent


def test_service_model_has_required_columns() -> None:
    columns = set(Service.__table__.columns.keys())

    assert {
        "id",
        "name",
        "owner",
        "repository_url",
        "technology_stack",
        "status",
        "documentation_url",
        "created_at",
    }.issubset(columns)


def test_experiment_models_have_required_columns() -> None:
    session_columns = set(ExperimentSession.__table__.columns.keys())
    event_columns = set(TaskEvent.__table__.columns.keys())

    assert {
        "id",
        "participant_code",
        "condition",
        "task_variant",
        "started_at",
        "ended_at",
        "completed",
    }.issubset(session_columns)

    assert {
        "id",
        "session_id",
        "event_type",
        "details",
        "occurred_at",
    }.issubset(event_columns)


def test_service_name_is_unique(tmp_path) -> None:
    test_engine = get_engine(
        f"sqlite:///{tmp_path / 'unique_service.db'}"
    )
    init_db(test_engine)

    try:
        with Session(test_engine) as db:
            db.add_all(
                [
                    Service(
                        name="test-service",
                        owner="team-a",
                        technology_stack="Python",
                    ),
                    Service(
                        name="test-service",
                        owner="team-b",
                        technology_stack="Java",
                    ),
                ]
            )

            with pytest.raises(IntegrityError):
                db.commit()
    finally:
        test_engine.dispose()


def test_experiment_condition_constraint_exists() -> None:
    constraints = ExperimentSession.__table__.constraints

    condition_constraint = next(
        constraint
        for constraint in constraints
        if constraint.name == "check_experiment_condition"
    )

    assert "A" in str(condition_constraint.sqltext)
    assert "B" in str(condition_constraint.sqltext)
    assert "C" in str(condition_constraint.sqltext)


def test_experiment_session_and_task_event_relationship(tmp_path) -> None:
    test_engine = get_engine(
        f"sqlite:///{tmp_path / 'relationships.db'}"
    )
    init_db(test_engine)

    try:
        with Session(test_engine) as db:
            experiment = ExperimentSession(
                participant_code="P001",
                condition="B",
                task_variant="variant-1",
            )

            experiment.events.append(
                TaskEvent(
                    event_type="task_started",
                    details="Participant started the task.",
                )
            )

            db.add(experiment)
            db.commit()

            session_id = experiment.id

        with Session(test_engine) as db:
            saved_session = db.get(ExperimentSession, session_id)

            assert saved_session is not None
            assert len(saved_session.events) == 1
            assert saved_session.events[0].event_type == "task_started"

            db.delete(saved_session)
            db.commit()

            assert db.get(ExperimentSession, session_id) is None
            assert db.query(TaskEvent).count() == 0
    finally:
        test_engine.dispose()


def test_database_contains_expected_tables(tmp_path) -> None:
    test_engine = get_engine(
        f"sqlite:///{tmp_path / 'schema.db'}"
    )
    init_db(test_engine)

    try:
        table_names = set(inspect(test_engine).get_table_names())

        assert {
            "services",
            "experiment_sessions",
            "task_events",
        }.issubset(table_names)
    finally:
        test_engine.dispose()