from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.plan import Plan


class ReviewStatus(StrEnum):
    GENERATING = "generating"
    READY = "ready"
    FAILED = "failed"
    SUPERSEDED = "superseded"


class ReviewCreatedBy(StrEnum):
    USER = "user"
    SYSTEM = "system"


class Review(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "plan_id",
            "user_id",
            name="uq_reviews_id_plan_user",
        ),
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_reviews_user_idempotency",
        ),
        UniqueConstraint(
            "id",
            "user_id",
            name="uq_reviews_id_user",
        ),
        ForeignKeyConstraint(
            ["plan_id", "user_id"],
            ["plans.id", "plans.user_id"],
            name="fk_revires_plan_user",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["plan_version_id", "plan_id", "user_id"],
            ["plan_versions.id", "plan_versions.plan_id", "plan_versions.user_id"],
            name="fk_reviews_plan_version",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "period_end >= period_start",
            name="period_order",
        ),
        CheckConstraint(
            "status IN ('generating', 'ready', 'failed', 'superseded')",
            name="status_values",
        ),
        CheckConstraint(
            "created_at IN ('user', 'system')",
            name="created_by_values",
        ),
        CheckConstraint(
            "status <> 'ready', OR content IS NOT NULL",
            name="ready_content_required",
        ),
        CheckConstraint(
            "status <> 'failed' OR failure_reason IS NOT NULL",
            name="failed_reason_required",
        ),
        Index("ix_reviews_plan_period", "plan_id", "period_start"),
        Index("ix_revirews_user_status", "user_id", "status"),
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
    plan_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    period_start: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    period_end: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    status: Mapped[ReviewStatus] = mapped_column(
        String(20),
        nullable=False,
        default=ReviewStatus.GENERATING,
        server_default=ReviewStatus.GENERATING.value,
    )
    created_by: Mapped[ReviewCreatedBy] = mapped_column(
        String(20),
        nullable=False,
        default=ReviewCreatedBy.USER,
        server_default=ReviewCreatedBy.USER.value,
    )
    content: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    failure_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    generated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    plan: Mapped[Plan] = relationship(back_populates="reviews")
