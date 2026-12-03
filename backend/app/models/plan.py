from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.goal import Goal

if TYPE_CHECKING:
    from app.models.check_in import CheckIn
    from app.models.follow_up_schedule import FollowUpSchedule
    from app.models.milestone import Milestone
    from app.models.plan_change_proposal import PlanChangeProposal
    from app.models.plan_version import PlanVersion
    from app.models.review import Review
    from app.models.task import Task
    from app.models.user import User


class PlanStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Plan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "plans"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_plans_id_user"),
        ForeignKeyConstraint(
            ["goal_id", "user_id"],
            ["goals.id", "goals.user_id"],
            name="fk_plans_goal_id",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "status IN ('draft', 'active', 'paused', 'completed', 'cancelled')",
            name="status_values",
        ),
        Index("ix_plans_user_status", "user_id", "status"),
        Index(
            "uq_plans_goal_executable",
            "goal_id",
            unique=True,
            postgresql_where=text("status IN ('active', 'paused')"),
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    goal_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    status: Mapped[PlanStatus] = mapped_column(
        String(20),
        nullable=False,
        default=PlanStatus.DRAFT,
        server_default=PlanStatus.DRAFT.value,
    )

    user: Mapped[User] = relationship(
        back_populates="plans",
        overlaps="plans",
    )
    goal: Mapped[Goal] = relationship(
        back_populates="plans",
        overlaps="user",
    )
    versions: Mapped[list[PlanVersion]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    milestones: Mapped[list[Milestone]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    tasks: Mapped[list[Task]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        overlaps="tasks",
    )
    check_ins: Mapped[list[CheckIn]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    change_proposals: Mapped[list[PlanChangeProposal]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    reviews: Mapped[list[Review]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    follow_up_schedules: Mapped[list[FollowUpSchedule]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
