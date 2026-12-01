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
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.insight_evidence import InsightEvidence
    from app.models.user import User


class ProfileInsightStatus(StrEnum):
    CANDIDATE = "candidate"
    SUPPORTED = "supported"
    CONFIRMATION_REQUESTED = "confirmation_requested"
    USER_CONFIRMED = "user_confirmed"
    REJECTED = "rejected"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"


class ProfileInsight(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "profile_insights"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "user_id",
            name="uq_profile_insights_id_user",
        ),
        ForeignKeyConstraint(
            ["source_review_id", "user_id"],
            ["reviews.id", "reviews.user_id"],
            name="fk_profile_insights_source_review",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["resulting_fact_id", "user_id"],
            ["profile_facts.id", "profile_facts.user_id"],
            name="fk_profile_insights_resulting_fact",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ("
            "'candidate', 'supported', 'confirmation_requested', "
            "'user_confirmed', 'rejected', 'expired', 'superseded')",
            name="status_values",
        ),
        CheckConstraint(
            "evidence_score BETWEEN 0 AND 100",
            name="evidence_score_range",
        ),
        CheckConstraint(
            "jsonb_typeof(scope) = 'object'",
            name="scope_is_object",
        ),
        CheckConstraint(
            "jsonb_typeof(conclusion) = 'object'",
            name="conclusion_is_object",
        ),
        CheckConstraint(
            "jsonb_typeof(scoring_details) = 'object'",
            name="scoring_details_is_object",
        ),
        CheckConstraint(
            "status <> 'user_confirmed' OR resulting_fact_id IS NOT NULL",
            name="confirmed_insight_fact_required",
        ),
        Index("ix_profile_insights_user_status", "user_id", "status"),
        Index("ix_profile_insights_user_dimension", "user_id", "dimension"),
        Index("ix_profile_insights_expires_at", "expires_at"),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_review_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )
    resulting_fact_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )
    dimension: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    conclusion: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )
    scope: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    evidence_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    scoring_details: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    status: Mapped[ProfileInsightStatus] = mapped_column(
        String(32),
        nullable=False,
        default=ProfileInsightStatus.CANDIDATE,
        server_default=ProfileInsightStatus.CANDIDATE.value,
    )
    last_prompted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="profile_insights")
    evidence: Mapped[list[InsightEvidence]] = relationship(
        back_populates="insight",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
