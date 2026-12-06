from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession, AuthSessionStatus


async def revoke_auth_session(
    db: AsyncSession,
    auth_session: AuthSession,
) -> None:
    if auth_session.status != AuthSessionStatus.ACTIVE:
        return

    now = datetime.now(UTC)
    auth_session.status = AuthSessionStatus.REVOKED
    auth_session.revoked_at = now
    auth_session.revoke_reason = "user_logout"
    auth_session.last_used_at = now
    await db.flush()
