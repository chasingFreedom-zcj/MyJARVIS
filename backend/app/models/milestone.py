from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.plan import Plan
    from app.models.task import Task


class Milestone(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "milestones"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "plan_id",
            "user_id",
            name="uq_milestones_id_plan_user",
        ),
        UniqueConstraint(
            "plan_id",
            "sequence",
            name="uq_milestones_plan_sequence",
        ),
        ForeignKeyConstraint(
            ["plan_id", "user_id"],
            ["plans.id", "plans.user_id"],
            name="fk_milestones_plan_user",
            ondelete="CASCADE",
        ),
        CheckConstraint("sequence >= 0", name="sequence_non_negative"),
        Index("ix_milestones_plan_achieved", "plan_id", "achieved_at"),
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
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    success_criteria: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    sequence: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    target_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    achieved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    plan: Mapped[Plan] = relationship(back_populates="milestones")
    tasks: Mapped[list[Task]] = relationship(
        back_populates="milestone",
        passive_deletes=True,
    )

    @property
    def is_achieved(self) -> bool:
        return self.achieved_at is not None
