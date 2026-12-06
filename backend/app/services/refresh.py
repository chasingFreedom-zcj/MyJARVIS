import hmac
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession, AuthSessionStatus
from app.models.user import User, UserStatus
from app.services.tokens import (
    create_access_token,
    generate_opaque_token,
    hash_identifier,
    hash_token,
)


class InvalidRefreshTokenError(Exception):
    pass


class RefreshTokenReuseError(Exception):
    pass


class InvalidCsrfTokenError(Exception):
    pass


@dataclass(frozen=True)
class RefreshResult:
    user: User
    access_token: str
    refresh_token: str
    csrf_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime


def validate_refresh_csrf(
    auth_session: AuthSession,
    *,
    header_token: str | None,
    cookie_token: str | None,
) -> bool:
    if not header_token or not cookie_token:
        return False
    if not hmac.compare_digest(header_token, cookie_token):
        return False
    if not auth_session.csrf_token_hash:
        return False

    return hmac.compare_digest(
        hash_token(header_token),
        auth_session.csrf_token_hash,
    )


async def rotate_refresh_token(
    db: AsyncSession,
    *,
    refresh_token: str,
    csrf_header_token: str | None,
    csrf_cookie_token: str | None,
    ip_address: str | None,
    user_agent: str | None,
) -> RefreshResult:
    token_hash = hash_token(refresh_token)
    now = datetime.now(UTC)

    result = await db.execute(
        select(AuthSession)
        .where(
            or_(
                AuthSession.refresh_token_hash == token_hash,
                AuthSession.previous_refresh_token_hash == token_hash,
            )
        )
        .with_for_update()
    )
    auth_session = result.scalar_one_or_none()

    if (
        auth_session is None
        or auth_session.status != AuthSessionStatus.ACTIVE
        or auth_session.revoked_at is not None
        or auth_session.expires_at <= now
    ):
        raise InvalidRefreshTokenError

    if not validate_refresh_csrf(
        auth_session,
        header_token=csrf_header_token,
        cookie_token=csrf_cookie_token,
    ):
        raise InvalidCsrfTokenError

    user = await db.get(User, auth_session.user_id)
    if user is None or user.status != UserStatus.ACTIVE:
        raise InvalidRefreshTokenError

    if auth_session.previous_refresh_token_hash is not None and hmac.compare_digest(
        auth_session.previous_refresh_token_hash,
        token_hash,
    ):
        auth_session.status = AuthSessionStatus.REVOKED
        auth_session.revoked_at = now
        auth_session.revoke_reason = "refresh_token_reuse"
        auth_session.last_used_at = now
        await db.flush()
        raise RefreshTokenReuseError

    if not hmac.compare_digest(auth_session.refresh_token_hash, token_hash):
        raise InvalidRefreshTokenError

    new_refresh_token = generate_opaque_token()
    new_csrf_token = generate_opaque_token()

    auth_session.previous_refresh_token_hash = auth_session.refresh_token_hash
    auth_session.refresh_token_hash = hash_token(new_refresh_token)
    auth_session.csrf_token_hash = hash_token(new_csrf_token)
    auth_session.rotation_counter += 1
    auth_session.last_rotated_at = now
    auth_session.last_used_at = now
    auth_session.user_agent = user_agent
    if ip_address:
        auth_session.ip_hash = hash_identifier(ip_address)

    access_token, access_expires_at = create_access_token(
        user_id=user.id,
        session_id=auth_session.id,
        now=now,
    )
    await db.flush()

    return RefreshResult(
        user=user,
        access_token=access_token,
        refresh_token=new_refresh_token,
        csrf_token=new_csrf_token,
        access_expires_at=access_expires_at,
        refresh_expires_at=auth_session.expires_at,
    )
