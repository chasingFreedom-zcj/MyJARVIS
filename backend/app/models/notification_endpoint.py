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
    LargeBinary,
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
    from app.models.user import User


class NotificationEndpointStatus(StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"


class NotificationEndpoint(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "notification_endpoints"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "user_id",
            name="uq_notification_endpoints_id_user",
        ),
        UniqueConstraint(
            "channel",
            "destination",
            name="uq_notification_endpoints_destination",
        ),
        CheckConstraint(
            "status IN ('active', 'revoked')",
            name="status_values",
        ),
        CheckConstraint(
            "length(channel) > 0",
            name="channel_not_empty",
        ),
        CheckConstraint(
            "length(destination) > 0",
            name="destination_not_empty",
        ),
        CheckConstraint(
            "status <> 'active' OR consent_at IS NOT NULL",
            name="active_endpoint_consent_required",
        ),
        CheckConstraint(
            "status <> 'active' OR revoked_at IS NULL",
            name="active_endpoint_not_revoked",
        ),
        CheckConstraint(
            "status <> 'revoked' OR revoked_at IS NOT NULL",
            name="revoked_time_required",
        ),
        Index("ix_notification_endpoints_user_status", "user_id", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    destination: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    encrypted_credentials: Mapped[bytes | None] = mapped_column(
        LargeBinary,
        nullable=True,
    )
    endpoint_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    device_label: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    status: Mapped[NotificationEndpointStatus] = mapped_column(
        String(20),
        nullable=False,
        default=NotificationEndpointStatus.ACTIVE,
        server_default=NotificationEndpointStatus.ACTIVE.value,
    )
    consent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_success_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_failure_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="notification_endpoints")
