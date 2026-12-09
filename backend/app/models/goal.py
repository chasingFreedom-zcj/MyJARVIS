from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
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
    from app.models.user import User


class GoalStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Goal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "goals"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_goals_id_user"),
        CheckConstraint(
            "domain ~ '^[a-z][a-z0-9_]{1,63}$'",
            name="domain_format",
        ),
        CheckConstraint(
            "status IN ('active', 'paused', 'completed', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint(
            "deadline IS NULL OR deadline >= start_date",
            name="date_order",
        ),
        Index("ix_goals_user_status", "user_id", "status"),
        Index("ix_goals_user_domain", "user_id", "domain"),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    domain: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    desired_outcome: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    constraints: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    context: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    start_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    deadline: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    status: Mapped[GoalStatus] = mapped_column(
        String(20),
        nullable=False,
        default=GoalStatus.ACTIVE,
        server_default=GoalStatus.ACTIVE.value,
    )

    user: Mapped[User] = relationship(back_populates="goals")
    plans: Mapped[list[Plan]] = relationship(
        back_populates="goal",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
