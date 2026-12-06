import os

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.auth_context import (
    InvalidAccessTokenError,
    resolve_current_user,
)
from app.services.tokens import create_access_token
from tests.factories import create_auth_session, create_user


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_resolve_current_user_from_valid_cookie_token(
    db_session: AsyncSession,
) -> None:
    user = await create_user(db_session)
    auth_session = await create_auth_session(db_session, user)
    token, _ = create_access_token(
        user_id=user.id,
        session_id=auth_session.id,
    )

    current_user = await resolve_current_user(db_session, token)

    assert current_user.id == user.id


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_revoked_auth_session_rejects_access_token(
    db_session: AsyncSession,
) -> None:
    user = await create_user(db_session)
    auth_session = await create_auth_session(
        db_session,
        user,
        status="revoked",
    )
    token, _ = create_access_token(
        user_id=user.id,
        session_id=auth_session.id,
    )

    with pytest.raises(InvalidAccessTokenError):
        await resolve_current_user(db_session, token)
