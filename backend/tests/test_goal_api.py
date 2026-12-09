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
    create_goal,
    create_user,
)


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_goal_api_isolates_users(
    db_session: AsyncSession,
) -> None:
    user_a = await create_user(db_session)
    user_b = await create_user(db_session)
    goal_a = await create_goal(db_session, user_a, title="A 的目标")
    goal_b = await create_goal(db_session, user_b, title="B 的目标")
    session_a = await create_auth_session(db_session, user_a)

    token_a, _ = create_access_token(
        user_id=user_a.id,
        session_id=session_a.id,
    )

    async def override_database() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_database] = override_database

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            client.cookies.set(ACCESS_COOKIE_NAME, token_a)

            list_response = await client.get("/api/v1/goals")
            own_response = await client.get(f"/api/v1/goals/{goal_a.id}")
            other_response = await client.get(f"/api/v1/goals/{goal_b.id}")
            patch_other_response = await client.patch(
                f"/api/v1/goals/{goal_b.id}",
                json={"title": "越权修改"},
            )
    finally:
        app.dependency_overrides.clear()

    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1
    assert list_response.json()["items"][0]["id"] == str(goal_a.id)

    assert own_response.status_code == 200
    assert own_response.json()["id"] == str(goal_a.id)

    assert other_response.status_code == 404
    assert patch_other_response.status_code == 404
