from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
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
from app.models.plan import Plan


class PlanVersionStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    DISCARDED = "discarded"


class PlanVersionChangeType(StrEnum):
    INITIAL = "initial"
    AUTOMATIC = "automatic"
    APPROVED = "approved"
    MANUAL = "manual"


class PlanVersionCreatedBy(StrEnum):
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


class PlanVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "plan_versions"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "plan_id",
            "user_id",
            name="uq_plan_versions_id_plan_user",
        ),
        UniqueConstraint(
            "plan_id",
            "version_number",
            name="uq_plan_versions_plan_number",
        ),
        ForeignKeyConstraint(
            ["plan_id", "user_id"],
            ["plans.id", "plans.user_id"],
            name="fk_plan_versions_plan_user",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["base_version_id", "plan_id", "user_id"],
            [
                "plan_versions.id",
                "plan_versions.plan_id",
                "plan_versions.user_id",
            ],
            name="fk_plan_versions_base_same_plan",
        ),
        CheckConstraint("version_number >= 1", name="version_number_positive"),
        CheckConstraint(
            "status IN ('draft', 'active', 'superseded', 'discarded')",
            name="status_values",
        ),
        CheckConstraint(
            "change_type IN ('initial', 'automatic', 'approved', 'manual')",
            name="change_type_values",
        ),
        CheckConstraint(
            "created_by IN ('user', 'agent', 'system')",
            name="created_by_values",
        ),
        Index("ix_plan_versions_plan_created", "plan_id", "created_at"),
        Index(
            "uq_plan_versions_active_plan",
            "plan_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    plan_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    base_version_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )
    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )
    change_type: Mapped[PlanVersionChangeType] = mapped_column(
        String(20),
        nullable=False,
        default=PlanVersionChangeType.INITIAL,
        server_default=PlanVersionChangeType.INITIAL.value,
    )
    change_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    created_by: Mapped[PlanVersionCreatedBy] = mapped_column(
        String(20),
        nullable=False,
        default=PlanVersionCreatedBy.USER,
        server_default=PlanVersionCreatedBy.USER.value,
    )
    status: Mapped[PlanVersionStatus] = mapped_column(
        String(20),
        nullable=False,
        default=PlanVersionStatus.DRAFT,
        server_default=PlanVersionStatus.DRAFT.value,
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    plan: Mapped[Plan] = relationship(back_populates="versions")
