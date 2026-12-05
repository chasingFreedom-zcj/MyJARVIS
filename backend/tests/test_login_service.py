import os

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession
from app.schemas.auth import LoginRequest
from app.services.login import (
    InvalidCredentialsError,
    authenticate_user,
)
from app.services.passwords import hash_password, verify_password
from app.services.tokens import hash_token
from tests.factories import create_user


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_login_creates_hashed_auth_session(
    db_session: AsyncSession,
) -> None:
    user = await create_user(
        db_session,
        password_hash=hash_password("correct-password"),
    )
    result = await authenticate_user(
        db_session,
        LoginRequest(
            email=user.email,
            password="correct-password",
        ),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    auth_session = await db_session.scalar(
        select(AuthSession).where(AuthSession.id == result.session_id)
    )

    assert auth_session is not None
    assert auth_session.user_id == user.id
    assert auth_session.refresh_token_hash == hash_token(result.refresh_token)
    assert result.refresh_token not in auth_session.refresh_token_hash
    assert verify_password(
        "correct-password",
        user.password_hash,
    )


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_login_rejects_wrong_password(
    db_session: AsyncSession,
) -> None:
    user = await create_user(
        db_session,
        password_hash=hash_password("correct-password"),
    )

    with pytest.raises(InvalidCredentialsError):
        await authenticate_user(
            db_session,
            LoginRequest(
                email=user.email,
                password="wrong-password",
            ),
            ip_address=None,
            user_agent=None,
        )
