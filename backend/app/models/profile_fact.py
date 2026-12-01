from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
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
    from app.models.user import User


class ProfileFactStatus(StrEnum):
    PENDING_CONFIRMATION = "pending_confirmation"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"
    DELETED = "deleted"


class ProfileFact(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "profile_facts"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "user_id",
            name="uq_profile_facts_id_user",
        ),
        CheckConstraint(
            "status IN ('pending_confirmation', 'confirmed', 'rejected','superseded', 'deleted')",
            name="status_values",
        ),
        CheckConstraint(
            "valid_until IS NULL OR valid_from IS NULL OR valid_until > valid_from",
            name="validity_order",
        ),
        Index(
            "ix_profile_facts_user_category_key",
            "user_id",
            "category",
            "key",
        ),
        Index(
            "uq_profile_facts_confirmed_key",
            "user_id",
            "key",
            unique=True,
            postgresql_where=text("status = 'confirmed' AND valid_until IS NULL"),
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    key: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )
    value: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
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
    status: Mapped[ProfileFactStatus] = mapped_column(
        String(32),
        nullable=False,
        default=ProfileFactStatus.PENDING_CONFIRMATION,
        server_default=ProfileFactStatus.PENDING_CONFIRMATION.value,
    )
    valid_from: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    valid_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="profile_facts")
