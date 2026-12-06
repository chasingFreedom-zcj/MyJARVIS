from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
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
    from app.models.user import User


class AuthSessionStatus(StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"


class AuthSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "auth_sessions"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "user_id",
            name="uq_auth_sessions_id_user",
        ),
        UniqueConstraint(
            "refresh_token_hash",
            name="uq_auth_sessions_refresh_hash",
        ),
        CheckConstraint(
            "status IN ('active', 'revoked', 'expired')",
            name="status_values",
        ),
        CheckConstraint(
            "rotation_counter >= 0",
            name="rotation_counter_non_negative",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="expiry_after_creation",
        ),
        CheckConstraint(
            "refresh_token_hash ~ '^[0-9a-f]{64}$'",
            name="refresh_hash_format",
        ),
        CheckConstraint(
            "previous_refresh_token_hash IS NULL "
            "OR previous_refresh_token_hash <> refresh_token_hash",
            name="refresh_hashes_different",
        ),
        CheckConstraint(
            "csrf_token_hash IS NULL OR csrf_token_hash ~ '^[0-9a-f]{64}$'",
            name="csrf_hash_format",
        ),
        CheckConstraint(
            "status <> 'active' OR revoked_at IS NULL",
            name="active_session_not_revoked",
        ),
        CheckConstraint(
            "status <> 'revoked' OR revoked_at IS NOT NULL",
            name="revoked_time_required",
        ),
        Index("ix_auth_sessions_user_status", "user_id", "status"),
        Index("ix_auth_sessions_expires_at", "expires_at"),
        Index(
            "ix_auth_sessions_previous_refresh_hash",
            "previous_refresh_token_hash",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    refresh_token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    previous_refresh_token_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    csrf_token_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    rotation_counter: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    status: Mapped[AuthSessionStatus] = mapped_column(
        String(20),
        nullable=False,
        default=AuthSessionStatus.ACTIVE,
        server_default=AuthSessionStatus.ACTIVE.value,
    )
    device_label: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    ip_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    user_agent: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_rotated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    revoke_reason: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="auth_sessions")
