from dataclasses import dataclass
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


@dataclass(frozen=True)
class AuthContext:
    user: User
    auth_session: AuthSession


async def resolve_auth_context(
    db: AsyncSession,
    access_token: str,
) -> AuthContext:
    try:
        payload = decode_access_token(access_token)
        user_id = UUID(str(payload["sub"]))
        session_id = UUID(str(payload["sid"]))
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        raise InvalidAccessTokenError from exc

    if payload.get("type") != "access":
        raise InvalidAccessTokenError

    now = datetime.now(UTC)
    result = await db.execute(
        select(User, AuthSession)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            User.id == user_id,
            User.status == UserStatus.ACTIVE,
            AuthSession.id == session_id,
            AuthSession.user_id == user_id,
            AuthSession.status == AuthSessionStatus.ACTIVE,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
    )
    row = result.one_or_none()
    if row is None:
        raise InvalidAccessTokenError

    user, auth_session = row
    return AuthContext(user=user, auth_session=auth_session)


async def resolve_current_user(
    db: AsyncSession,
    access_token: str,
) -> User:
    context = await resolve_auth_context(db, access_token)
    return context.user
