from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin


class DependencyType(StrEnum):
    FINISH_TO_START = "finish_to_start"


class DependencyCreatedBy(StrEnum):
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


class TaskDependency(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "task_dependencies"
    __table_args__ = (
        UniqueConstraint(
            "predecessor_task_id",
            "successor_task_id",
            name="uq_task_dependencies_pair",
        ),
        ForeignKeyConstraint(
            ["predecessor_task_id", "plan_id", "user_id"],
            ["tasks.id", "tasks.plan_id", "tasks.user_id"],
            name="fk_task_dependencies_predecessor",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["successor_task_id", "plan_id", "user_id"],
            ["tasks.id", "tasks.plan_id", "tasks.user_id"],
            name="fk_task_dependencies_successor",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "predecessor_task_id <> successor_task_id",
            name="different_tasks",
        ),
        CheckConstraint(
            "dependency_type = 'finish_to_start'",
            name="dependency_type_value",
        ),
        CheckConstraint(
            "created_by IN ('user', 'agent', 'system')",
            name="created_by_values",
        ),
        Index("ix_task_dependencies_plan", "plan_id"),
        Index("ix_task_dependencies_predecessor", "predecessor_task_id"),
        Index("ix_task_dependencies_successor", "successor_task_id"),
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
    predecessor_task_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    successor_task_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    dependency_type: Mapped[DependencyType] = mapped_column(
        String(30),
        nullable=False,
        default=DependencyType.FINISH_TO_START,
        server_default=DependencyType.FINISH_TO_START.value,
    )
    created_by: Mapped[DependencyCreatedBy] = mapped_column(
        String(20),
        nullable=False,
        default=DependencyCreatedBy.USER,
        server_default=DependencyCreatedBy.USER.value,
    )
