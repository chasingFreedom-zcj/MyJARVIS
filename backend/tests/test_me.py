import os
from collections.abc import AsyncIterator

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.main import app
from app.services.tokens import ACCESS_COOKIE_NAME, create_access_token
from tests.factories import create_auth_session, create_user


def test_me_requires_cookie(client: TestClient) -> None:
    response = client.get("/api/v1/me")

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "认证无效或已过期"


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_me_isolates_authenticated_user(db_session: AsyncSession) -> None:
    user_a = await create_user(db_session)
    user_b = await create_user(db_session)
    auth_session_a = await create_auth_session(db_session, user_a)
    auth_session_b = await create_auth_session(db_session, user_b)

    token_a, _ = create_access_token(
        user_id=user_a.id,
        session_id=auth_session_a.id,
    )
    token_b, _ = create_access_token(
        user_id=user_b.id,
        session_id=auth_session_b.id,
    )
    mismatched_token, _ = create_access_token(
        user_id=user_a.id,
        session_id=auth_session_b.id,
    )

    async def override_database() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_database] = override_database
    transport = ASGITransport(app=app)

    try:
        async with AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            response_a = await client.get(
                "/api/v1/me",
                cookies={ACCESS_COOKIE_NAME: token_a},
            )
            response_b = await client.get(
                "/api/v1/me",
                cookies={ACCESS_COOKIE_NAME: token_b},
            )
            mismatched_response = await client.get(
                "/api/v1/me",
                cookies={ACCESS_COOKIE_NAME: mismatched_token},
            )
    finally:
        app.dependency_overrides.clear()

    assert response_a.status_code == 200
    assert response_a.json()["id"] == str(user_a.id)

    assert response_b.status_code == 200
    assert response_b.json()["id"] == str(user_b.id)

    assert mismatched_response.status_code == 401
    assert mismatched_response.json()["error"]["message"] == "认证无效或已过期"


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_me_rejects_revoked_session(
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

    async def override_database() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_database] = override_database

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            response = await client.get(
                "/api/v1/me",
                cookies={ACCESS_COOKIE_NAME: token},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "认证无效或已过期"
