from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.models.auth_session import AuthSession
from app.models.user import User, UserStatus
from app.schemas.auth import LoginRequest
from app.services.passwords import verify_password
from app.services.tokens import (
    create_access_token,
    generate_opaque_token,
    hash_identifier,
    hash_token,
)

DUMMY_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$"
    "xB8vTvzNqWFaZDZMU++i2w$"
    "BiAF2NZfnUu1yEM7S+Tkssx+9Jf1Ge7gxiQkId2VfGQ"
)


class InvalidCredentialsError(Exception):
    pass


@dataclass(frozen=True)
class LoginResult:
    user: User
    session_id: UUID
    access_token: str
    refresh_token: str
    csrf_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime


async def authenticate_user(
    session: AsyncSession,
    data: LoginRequest,
    *,
    ip_address: str | None,
    user_agent: str | None,
) -> LoginResult:
    user = await session.scalar(select(User).where(User.email == data.email))

    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    password_valid = await run_in_threadpool(
        verify_password,
        data.password,
        password_hash,
    )

    if user is None or not password_valid or user.status != UserStatus.ACTIVE:
        raise InvalidCredentialsError()

    now = datetime.now(UTC)
    session_id = uuid4()
    refresh_token = generate_opaque_token()
    csrf_token = generate_opaque_token()
    refresh_expires_at = now + timedelta(days=settings.refresh_token_ttl_days)

    auth_session = AuthSession(
        id=session_id,
        user_id=user.id,
        refresh_token_hash=hash_token(refresh_token),
        csrf_token_hash=hash_token(csrf_token),
        status="active",
        device_label="web",
        ip_hash=hash_identifier(ip_address) if ip_address else None,
        user_agent=user_agent,
        last_used_at=now,
        expires_at=refresh_expires_at,
    )
    access_token, access_expires_at = create_access_token(
        user_id=user.id,
        session_id=session_id,
        now=now,
    )

    user.last_login_at = now
    session.add(auth_session)
    await session.flush()

    return LoginResult(
        user=user,
        session_id=session_id,
        access_token=access_token,
        refresh_token=refresh_token,
        csrf_token=csrf_token,
        access_expires_at=access_expires_at,
        refresh_expires_at=refresh_expires_at,
    )
