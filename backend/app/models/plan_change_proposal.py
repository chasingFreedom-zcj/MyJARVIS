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
    from app.models.plan import Plan


class PlanChangeRiskLevel(StrEnum):
    AUTOMATIC = "automatic"
    CONFIRMATION_REQUIRED = "confirmation_required"


class PlanChangeProposalStatus(StrEnum):
    PENDING_APPROVAL = "pending_approval"
    APPLIED = "applied"
    REJECTED = "rejected"
    EXPIRED = "expired"


class PlanChangeCreatedBy(StrEnum):
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


class PlanChangeProposal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "plan_change_proposals"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "plan_id",
            "user_id",
            name="uq_plan_change_proposals_id_plan_user",
        ),
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_plan_change_proposals_user_idempotency",
        ),
        ForeignKeyConstraint(
            ["plan_id", "user_id"],
            ["plans.id", "plans.user_id"],
            name="fk_plan_change_proposals_plan_user",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["base_version_id", "plan_id", "user_id"],
            ["plan_versions.id", "plan_versions.plan_id", "plan_versions.user_id"],
            name="fk_plan_change_proposals_applied_version",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "risk_level IN ('automatic', 'confirmation_required')",
            name="status_level_values",
        ),
        CheckConstraint(
            "status IN ('pending_approval', 'applied', 'rejected', 'expired')",
            name="status_values",
        ),
        CheckConstraint(
            "created_by IN ('user', 'agent', 'system')",
            name="created_by_values",
        ),
        CheckConstraint(
            "status <> 'applied' OR applied_version_id IS NOT NULL",
            name="applied_version_required",
        ),
        CheckConstraint(
            "status NOT IN ('applied', 'rejected') OR decided_at IS NOT NULL",
            name="decision_time_required",
        ),
        Index(
            "ix_plan_change_proposals_plan_status",
            "plan_id",
            "status",
        ),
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
    base_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    applied_version_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    changes: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
    )
    evidence_ids: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    risk_level: Mapped[PlanChangeRiskLevel] = mapped_column(
        String(32),
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    created_by: Mapped[PlanChangeCreatedBy] = mapped_column(
        String(20),
        nullable=False,
    )
    status: Mapped[PlanChangeProposalStatus] = mapped_column(
        String(24),
        nullable=False,
        default=PlanChangeProposalStatus.PENDING_APPROVAL,
        server_default=PlanChangeProposalStatus.PENDING_APPROVAL.value,
    )
    decided_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    decision_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    plan: Mapped[Plan] = relationship(back_populates="change_proposals")
