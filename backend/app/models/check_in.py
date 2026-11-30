from __future__ import annotations

from datetime import datetime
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
    from app.models.plan import Plan
    from app.models.task_update import TaskUpdate


class CheckIn(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "check_ins"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "plan_id",
            "user_id",
            name="uq_check_ins_id_plan_user",
        ),
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_check_ins_user_idempotency",
        ),
        ForeignKeyConstraint(
            ["plan_id", "user_id"],
            ["plans.id", "plans.user_id"],
            name="fk_check_ins_plan_user",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "available_minutes IS NULL OR available_minutes BETWEEN 0 AND 10080",
            name="available_minutes_range",
        ),
        Index("ix_check_ins_plan_occurred", "plan_id", "occurred_at"),
        Index("ix_check_ins_user_occurred", "user_id", "occurred_at"),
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
    idempotency_key: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    available_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    source_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    source_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )

    plan: Mapped[Plan] = relationship(back_populates="check_ins")
    task_updates: Mapped[list[TaskUpdate]] = relationship(
        back_populates="check_in",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
