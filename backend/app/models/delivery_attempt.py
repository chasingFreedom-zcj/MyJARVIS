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
from app.models.common import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.notification_job import NotificationJob


class DeliveryAttemptStatus(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DeliveryAttempt(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "delivery_attempts"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "user_id",
            name="uq_delivery_attempts_id_user",
        ),
        UniqueConstraint(
            "notification_job_id",
            "notification_endpoint_id",
            "attempt_number",
            name="uq_delivery_attempts_job_endpoint_number",
        ),
        ForeignKeyConstraint(
            ["notification_job_id", "user_id"],
            ["notification_jobs.id", "notification_jobs.user_id"],
            name="fk_delivery_attempts_job_user",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["notification_endpoint_id", "user_id"],
            ["notification_endpoints.id", "notification_endpoints.user_id"],
            name="fk_delivery_attempts_endpoint_user",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('succeeded', 'failed', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint("attempt_number > 0", name="attempt_number_positive"),
        CheckConstraint(
            "jsonb_typeof(delivery_metadata) = 'object'",
            name="delivery_metadata_is_object",
        ),
        CheckConstraint(
            "status <> 'succeeded' OR completed_at IS NOT NULL",
            name="success_time_required",
        ),
        CheckConstraint(
            "status <> 'failed' OR error_code IS NOT NULL",
            name="failed_error_code_required",
        ),
        Index(
            "ix_delivery_attempts_job_created",
            "notification_job_id",
            "created_at",
        ),
        Index(
            "ix_delivery_attempts_endpoint_created",
            "notification_endpoint_id",
            "created_at",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    notification_job_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    notification_endpoint_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    attempt_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    status: Mapped[DeliveryAttemptStatus] = mapped_column(
        String(20),
        nullable=False,
    )
    provider_message_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )
    delivery_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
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

    notification_job: Mapped[NotificationJob] = relationship(back_populates="delivery_attempts")
