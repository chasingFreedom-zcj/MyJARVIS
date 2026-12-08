import os
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.main import app
from app.services.tokens import ACCESS_COOKIE_NAME, create_access_token
from tests.factories import (
    create_auth_session,
    create_profile,
    create_user,
)


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_profile_api_isolates_users(
    db_session: AsyncSession,
) -> None:
    user_a = await create_user(db_session)
    user_b = await create_user(db_session)
    await create_profile(db_session, user_a, headline="用户A")
    await create_profile(
        db_session,
        user_b,
        headline="用户B",
    )
    session_a = await create_auth_session(db_session, user_a)
    session_b = await create_auth_session(db_session, user_b)

    token_a, _ = create_access_token(user_id=user_a.id, session_id=session_a.id)
    token_b, _ = create_access_token(user_id=user_b.id, session_id=session_b.id)

    async def override_database() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_database] = override_database

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            client.cookies.set(ACCESS_COOKIE_NAME, token_a)
            response_a = await client.get("/api/v1/me/profile")

            client.cookies.set(ACCESS_COOKIE_NAME, token_b)
            response_b = await client.get("/api/v1/me/profile")
    finally:
        app.dependency_overrides.clear()

    assert response_a.status_code == 200
    assert response_a.json()["user_id"] == str(user_a.id)
    assert response_a.json()["headline"] == "用户A"

    assert response_b.status_code == 200
    assert response_b.json()["user_id"] == str(user_b.id)
    assert response_b.json()["headline"] == "用户B"


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_profile_patch_updates_only_current_user(
    db_session: AsyncSession,
) -> None:
    user_a = await create_user(db_session)
    user_b = await create_user(db_session)
    profile_a = await create_profile(db_session, user_a)
    profile_b = await create_profile(
        db_session,
        user_b,
        headline="用户B原画像",
    )
    session_a = await create_auth_session(db_session, user_a)
    token_a, _ = create_access_token(user_id=user_a.id, session_id=session_a.id)

    async def override_database() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_database] = override_database

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            client.cookies.set(ACCESS_COOKIE_NAME, token_a)
            response = await client.patch(
                "/api/v1/me/profile",
                json={
                    "headline": "用户A新画像",
                    "summary": "只修改当前用户",
                },
            )
            forbidden_response = await client.patch(
                "/api/v1/me/profile",
                json={
                    "user_id": str(user_b.id),
                    "headline": "越权修改",
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["user_id"] == str(user_a.id)
    assert response.json()["headline"] == "用户A新画像"
    assert response.json()["revision"] == 2

    await db_session.refresh(profile_a)
    await db_session.refresh(profile_b)

    assert profile_a.headline == "用户A新画像"
    assert profile_b.headline == "用户B原画像"
    assert forbidden_response.status_code == 422
