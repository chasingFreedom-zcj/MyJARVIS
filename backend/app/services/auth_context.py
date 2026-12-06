from datetime import UTC, datetime
from uuid import UUID

import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession, AuthSessionStatus
from app.models.user import User, UserStatus
from app.services.tokens import decode_access_token


class InvalidAccessTokenError(Exception):
    pass


async def resolve_current_user(
    session: AsyncSession,
    access_token: str,
) -> User:
    try:
        payload = decode_access_token(access_token)
        user_id = UUID(str(payload["sub"]))
        session_id = UUID(str(payload["sid"]))
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        raise InvalidAccessTokenError from exc

    if payload.get("type") != "access":
        raise InvalidAccessTokenError

    now = datetime.now(UTC)
    user = await session.scalar(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            User.id == user_id,
            User.status == UserStatus.ACTIVE,
            AuthSession.id == session_id,
            AuthSession.status == AuthSessionStatus.ACTIVE,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
    )
    if user is None:
        raise InvalidAccessTokenError

    return user
