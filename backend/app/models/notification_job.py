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
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.delivery_attempt import DeliveryAttempt
    from app.models.follow_up_schedule import FollowUpSchedule


class NotificationJobStatus(StrEnum):
    PENDING = "pending"
    SENDING = "sending"
    RETRYING = "retrying"
    SENT = "sent"
    FAILED_PERMANENTLY = "failed_permanently"
    CANCELLED = "cancelled"


class NotificationJob(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "notification_jobs"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "user_id",
            name="uq_notification_jobs_id_user",
        ),
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_notification_jobs_user_idempotency",
        ),
        ForeignKeyConstraint(
            ["schedule_id", "plan_id", "user_id"],
            [
                "follow_up_schedules.id",
                "follow_up_schedules.plan_id",
                "follow_up_schedules.user_id",
            ],
            name="fk_notification_jobs_schedule_plan_user",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "status IN ("
            "'pending', 'sending', 'retrying', 'sent', "
            "'failed_permanently', 'cancelled'"
            ")",
            name="status_values",
        ),
        CheckConstraint(
            "attempt_count >= 0",
            name="attempt_count_non_negative",
        ),
        CheckConstraint(
            "jsonb_typeof(payload) = 'object'",
            name="payload_is_object",
        ),
        CheckConstraint(
            "status <> 'sending' OR locked_until IS NOT NULL",
            name="sending_lease_required",
        ),
        CheckConstraint(
            "status <> 'sent' OR sent_at IS NOT NULL",
            name="sent_time_required",
        ),
        Index(
            "ix_notification_jobs_schedule_status",
            "schedule_id",
            "status",
        ),
        Index("ix_notification_jobs_due", "status", "next_attempt_at"),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    schedule_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    plan_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    status: Mapped[NotificationJobStatus] = mapped_column(
        String(24),
        nullable=False,
        default=NotificationJobStatus.PENDING,
        server_default=NotificationJobStatus.PENDING.value,
    )
    scheduled_for: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    attempt_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    next_attempt_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    error_code: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    schedule: Mapped[FollowUpSchedule] = relationship(
        back_populates="notification_jobs",
    )
    delivery_attempts: Mapped[list[DeliveryAttempt]] = relationship(
        back_populates="notification_job",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
