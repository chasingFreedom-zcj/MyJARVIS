from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.common import CreatedAtMixin, UUIDPrimaryKeyMixin


class Source(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "sources"
    __table_args__ = (
        ForeignKeyConstraint(
            ["message_id", "user_id"],
            ["messages.id", "messages.user_id"],
            name="fk_sources_message_user",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["tool_call_id", "user_id"],
            ["tool_calls.id", "tool_calls.user_id"],
            name="fk_sources_tool_call_user",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "num_nonnulls(message_id, tool_call_id) = 1",
            name="exactly_one_owner",
        ),
        CheckConstraint(
            "length(title) > 0",
            name="title_not_empty",
        ),
        CheckConstraint(
            "length(url) > 0",
            name="url_not_empty",
        ),
        CheckConstraint(
            "length(quoted_excerpt) > 0",
            name="excerpt_not_empty",
        ),
        Index("ix_sources_message", "message_id"),
        Index("ix_sources_tool_call", "tool_call_id"),
        Index(
            "uq_sources_message_url",
            "message_id",
            "url",
            unique=True,
            postgresql_where=text("message_id IS NOT NULL"),
        ),
        Index(
            "uq_sources_tool_call_url",
            "tool_call_id",
            "url",
            unique=True,
            postgresql_where=text("tool_call_id IS NOT NULL"),
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    message_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )
    tool_call_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(
        String(300),
        nullable=False,
    )
    url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    quoted_excerpt: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
