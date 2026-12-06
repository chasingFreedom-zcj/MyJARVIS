import os

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSessionStatus
from app.services.auth_context import (
    InvalidAccessTokenError,
    resolve_auth_context,
)
from app.services.logout import revoke_auth_session
from app.services.tokens import create_access_token
from tests.factories import create_auth_session, create_user


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_revoke_auth_session_invalidates_access_token(
    db_session: AsyncSession,
) -> None:
    user = await create_user(db_session)
    auth_session = await create_auth_session(db_session, user)
    token, _ = create_access_token(user_id=user.id, session_id=auth_session.id)

    context = await resolve_auth_context(db_session, token)
    await revoke_auth_session(db_session, context.auth_session)

    assert context.auth_session.status == AuthSessionStatus.REVOKED
    assert context.auth_session.revoked_at is not None
    assert context.auth_session.revoke_reason == "user_logout"

    with pytest.raises(InvalidAccessTokenError):
        await resolve_auth_context(db_session, token)
