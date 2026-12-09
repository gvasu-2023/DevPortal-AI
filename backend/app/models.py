from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    """Return the current UTC time."""
    return datetime.now(timezone.utc)


class Service(Base):
    """Represents a service registered in the developer platform."""

    __tablename__ = "services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        nullable=False,
        index=True,
    )
    owner: Mapped[str] = mapped_column(String(120), nullable=False)
    repository_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )
    technology_stack: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active",
    )
    documentation_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class ExperimentSession(Base):
    """Represents one participant's experimental task session."""

    __tablename__ = "experiment_sessions"

    __table_args__ = (
        CheckConstraint(
            "condition IN ('A', 'B', 'C')",
            name="check_experiment_condition",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    participant_code: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )
    condition: Mapped[str] = mapped_column(String(1), nullable=False)
    task_variant: Mapped[str] = mapped_column(String(64), nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    events: Mapped[list["TaskEvent"]] = relationship(
        back_populates="experiment_session",
        cascade="all, delete-orphan",
    )


class TaskEvent(Base):
    """Represents an event recorded during an experimental task."""

    __tablename__ = "task_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("experiment_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    experiment_session: Mapped["ExperimentSession"] = relationship(
        back_populates="events",
    )