import os

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import UserProfile
from app.schemas.auth import RegisterRequest
from app.services.passwords import verify_password
from app.services.registration import (
    EmailAlreadyRegisteredError,
    register_user_account,
)


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_register_user_creates_profile_and_hashes_password(
    db_session: AsyncSession,
) -> None:
    user = await register_user_account(
        db_session,
        RegisterRequest(
            email="Register-Test@Example.com",
            password="a-secure-password",
            display_name="注册测试用户",
        ),
    )

    assert user.email == "register-test@example.com"
    assert user.password_hash != "a-secure-password"
    assert verify_password("a-secure-password", user.password_hash)
    assert await db_session.get(UserProfile, user.id) is not None


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_register_user_rejects_duplicate_email(
    db_session: AsyncSession,
) -> None:
    request = RegisterRequest(
        email="Duplicate@Example.com",
        password="a-secure-password",
    )
    await register_user_account(db_session, request)

    with pytest.raises(EmailAlreadyRegisteredError):
        await register_user_account(db_session, request)
