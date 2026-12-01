from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.milestone import Milestone
    from app.models.plan import Plan
    from app.models.task_update import TaskUpdate


class TaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    DONE = "done"
    CANCELLED = "cancelled"


class Task(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tasks"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "plan_id",
            "user_id",
            name="uq_tasks_id_plan_user",
        ),
        ForeignKeyConstraint(
            ["plan_id", "user_id"],
            ["plans.id", "plans.user_id"],
            name="fk_tasks_plan_user",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["milestone_id", "plan_id", "user_id"],
            ["milestones.id", "milestones.plan_id", "milestones.user_id"],
            name="fk_tasks_milestones_plan_user",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('todo', 'in_progress', 'blocked', 'done', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint(
            "progress >= 0 AND progress <= 100",
            name="progress_range",
        ),
        CheckConstraint(
            "status <> 'todo' OR progress = 0",
            name="todo_progress_zero",
        ),
        CheckConstraint(
            "status <> 'done' OR progress = 100",
            name="done_progress_full",
        ),
        CheckConstraint(
            "estimated_minutes IS NULL OR estimated_minutes > 0",
            name="estimated_minutes_positive",
        ),
        Index("ix_tasks_user_status", "user_id", "status"),
        Index("ix_tasks_plan_status", "plan_id", "status"),
        Index("ix_tasks_milestone_status", "milestone_id", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    plan_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    milestone_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    estimated_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    progress: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    status: Mapped[TaskStatus] = mapped_column(
        String(20),
        nullable=False,
        default=TaskStatus.TODO,
        server_default=TaskStatus.TODO.value,
    )
    completion_criteria: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    due_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    plan: Mapped[Plan] = relationship(
        back_populates="tasks",
        overlaps="tasks",
    )
    milestone: Mapped[Milestone | None] = relationship(
        back_populates="tasks",
        overlaps="plan,tasks",
    )
    updates: Mapped[list[TaskUpdate]] = relationship(
        back_populates="task",
        passive_deletes=True,
        overlaps="task_updates",
    )
