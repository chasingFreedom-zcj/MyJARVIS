from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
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
from app.models.common import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.check_in import CheckIn
    from app.models.task import Task


class ReportedTaskStatus(StrEnum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    NOT_STARTED = "not_started"
    BLOCKED = "blocked"


class TaskUpdate(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "task_updates"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "plan_id",
            "user_id",
            name="uq_task_updates_id_plan_user",
        ),
        UniqueConstraint(
            "check_in_id",
            "task_id",
            name="uq_task_updates_check_in_task",
        ),
        ForeignKeyConstraint(
            ["check_in_id", "plan_id", "user_id"],
            ["check_ins.id", "check_ins.plan_id", "check_ins.user_id"],
            name="fk_task_updates_check_in_plan_user",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["task_id", "plan_id", "user_id"],
            ["tasks.id", "tasks.plan_id", "tasks.user_id"],
            name="fk_task_updates_task_plan_user",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "reported_status IN ('completed', 'partial', 'not_started', 'blocked')",
            name="reported_status_values",
        ),
        CheckConstraint(
            "progress IS NULL OR progress BETWEEN 0 AND 100",
            name="progress_range",
        ),
        CheckConstraint(
            "reported_status = 'blocked' OR progress IS NOT NULL",
            name="non_blocked_progress_required",
        ),
        CheckConstraint(
            "reported_status <> 'completed' OR progress = 100",
            name="completed_progress_full",
        ),
        CheckConstraint(
            "reported_status <> 'not_started' OR progress = 0",
            name="not_started_progress_zero",
        ),
        CheckConstraint(
            "reported_status <> 'partial' OR progress BETWEEN 1 AND 99",
            name="partial_progress_range",
        ),
        Index("ix_task_updates_task_created", "task_id", "created_at"),
        Index("ix_task_updates_check_in", "check_in_id"),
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
    check_in_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    task_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    reported_status: Mapped[ReportedTaskStatus] = mapped_column(
        String(20),
        nullable=False,
    )
    progress: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    check_in: Mapped[CheckIn] = relationship(
        back_populates="task_updates",
        overlaps="updates",
    )
    task: Mapped[Task] = relationship(
        back_populates="updates",
        overlaps="check_in,task_updates",
    )
