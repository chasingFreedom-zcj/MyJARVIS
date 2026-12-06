import os

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSessionStatus
from app.services.refresh import (
    InvalidCsrfTokenError,
    RefreshTokenReuseError,
    rotate_refresh_token,
)
from app.services.tokens import hash_token
from tests.factories import create_auth_session, create_user


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_refresh_token_rotation(
    db_session: AsyncSession,
) -> None:
    user = await create_user(db_session)
    auth_session = await create_auth_session(
        db_session,
        user,
        refresh_token="old-refresh-token",
        csrf_token="old-csrf-token",
    )

    result = await rotate_refresh_token(
        db_session,
        refresh_token="old-refresh-token",
        csrf_header_token="old-csrf-token",
        csrf_cookie_token="old-csrf-token",
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert result.refresh_token != "old-refresh-token"
    assert result.csrf_token != "old-csrf-token"
    assert auth_session.previous_refresh_token_hash == hash_token("old-refresh-token")
    assert auth_session.refresh_token_hash == hash_token(result.refresh_token)
    assert auth_session.rotation_counter == 1


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_old_refresh_token_reuse_revokes_session(
    db_session: AsyncSession,
) -> None:
    user = await create_user(db_session)
    auth_session = await create_auth_session(
        db_session,
        user,
        refresh_token="old-refresh-token",
        csrf_token="old-csrf-token",
    )
    result = await rotate_refresh_token(
        db_session,
        refresh_token="old-refresh-token",
        csrf_header_token="old-csrf-token",
        csrf_cookie_token="old-csrf-token",
        ip_address=None,
        user_agent=None,
    )

    with pytest.raises(RefreshTokenReuseError):
        await rotate_refresh_token(
            db_session,
            refresh_token="old-refresh-token",
            csrf_header_token=result.csrf_token,
            csrf_cookie_token=result.csrf_token,
            ip_address=None,
            user_agent=None,
        )

    assert auth_session.status == AuthSessionStatus.REVOKED
    assert auth_session.revoke_reason == "refresh_token_reuse"


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_refresh_rejects_invalid_csrf(
    db_session: AsyncSession,
) -> None:
    user = await create_user(db_session)
    await create_auth_session(
        db_session,
        user,
        refresh_token="refresh-token",
        csrf_token="expected-csrf",
    )

    with pytest.raises(InvalidCsrfTokenError):
        await rotate_refresh_token(
            db_session,
            refresh_token="refresh-token",
            csrf_header_token="wrong-csrf",
            csrf_cookie_token="wrong-csrf",
            ip_address=None,
            user_agent=None,
        )
