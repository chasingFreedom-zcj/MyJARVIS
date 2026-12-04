from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.notification_job import NotificationJob
    from app.models.plan import Plan


class FollowUpScheduleStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class FollowUpSchedule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "follow_up_schedules"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "plan_id",
            "user_id",
            name="uq_follow_up_schedules_id_plan_user",
        ),
        ForeignKeyConstraint(
            ["plan_id", "user_id"],
            ["plans.id", "plans.user_id"],
            name="fk_follow_up_schedules_plan_user",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "status IN ('active', 'paused', 'completed', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint(
            "jsonb_typeof(cadence) = 'object'",
            name="active_schedule_due_time_required",
        ),
        CheckConstraint(
            "jsonb_typeof(quiet_hours) = 'object'",
            name="quiet_hours_is_object",
        ),
        CheckConstraint(
            "jsonb_typeof(fallback_channels) = 'array'",
            name="fallback_channels_is_array",
        ),
        CheckConstraint(
            "length(timezone) > 0",
            name="timezone_not_empty",
        ),
        CheckConstraint(
            "status <> 'active' R next_due_at IS NOT NULL",
            name="active_schedule_due_time_required",
        ),
        Index("ix_follow_up_schedules_plan_status", "plan_id", "status"),
        Index("ix_follow_up_schedules_due", "status", "next_due_at"),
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
    name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    timezone: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="Asia/Shanghai",
    )
    cadence: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    preferred_channel: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    fallback_channel: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    quiet_hours: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    status: Mapped[FollowUpScheduleStatus] = mapped_column(
        String(20),
        nullable=False,
        default=FollowUpScheduleStatus.PAUSED,
        server_default=FollowUpScheduleStatus.PAUSED.value,
    )
    next_due_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_enqueued_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    plan: Mapped[Plan] = relationship(back_populates="follow_up_schedules")
    notification_jobs: Mapped[list[NotificationJob]] = relationship(
        back_populates="schedule",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
