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
from app.models.common import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.profile_insight import ProfileInsight


class InsightEvidenceDirection(StrEnum):
    SUPPORTING = "supporting"
    CONTRADICTING = "contradicting"


class InsightEvidence(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "insight_evidence"
    __table_args__ = (
        UniqueConstraint(
            "insight_id",
            "evidence_type",
            "evidence_id",
            "direction",
            name="uq_insight_evidence_source_direction",
        ),
        ForeignKeyConstraint(
            ["insight_id", "user_id"],
            ["profile_insights.id", "profile_insights.user_id"],
            name="fk_insight_evidence_insight_user",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "direction IN ('supporting', 'contradicting')",
            name="direction_values",
        ),
        CheckConstraint(
            "quality_score IS NULL OR quality_score BETWEEN 0 AND 100",
            name="quality_score_range",
        ),
        CheckConstraint(
            "jsonb_typeof(evidence_snapshot) = 'object'",
            name="evidence_snapshot_is_object",
        ),
        Index("ix_insight_evidence_insight", "insight_id"),
        Index("ix_insight_evidence_user_type", "user_id", "evidence_type"),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    insight_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    evidence_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    evidence_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    direction: Mapped[InsightEvidenceDirection] = mapped_column(
        String(20),
        nullable=False,
    )
    evidence_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    quality_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    insight: Mapped[ProfileInsight] = relationship(back_populates="evidence")
