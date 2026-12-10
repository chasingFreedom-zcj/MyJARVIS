import os
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.main import app
from app.services.tokens import ACCESS_COOKIE_NAME, create_access_token
from tests.factories import create_auth_session, create_goal, create_user


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_plan_creation_and_goal_isolation(
    db_session: AsyncSession,
) -> None:
    user_a = await create_user(db_session)
    user_b = await create_user(db_session)
    goal_a = await create_goal(db_session, user_a)
    goal_b = await create_goal(db_session, user_b)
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
            create_response = await client.post(
                f"/api/v1/goals/{goal_a.id}/plans",
                json={
                    "title": "八周准备计划",
                    "milestones": [
                        {
                            "title": "完成 SQL 基础",
                            "success_criteria": "完成三个独立查询",
                            "tasks": [
                                {
                                    "title": "完成窗口函数练习",
                                    "completion_criteria": "独立写出三个查询",
                                    "estimated_minutes": 120,
                                }
                            ],
                        }
                    ],
                },
            )
            list_response = await client.get(f"/api/v1/goals/{goal_a.id}/plans")
            other_goal_response = await client.post(
                f"/api/v1/goals/{goal_b.id}/plans",
                json={"title": "不允许的计划"},
            )
    finally:
        app.dependency_overrides.clear()

    assert create_response.status_code == 201
    body = create_response.json()
    assert body["plan"]["status"] == "draft"
    assert body["version"]["version_number"] == 1
    assert body["version"]["status"] == "draft"
    assert body["version"]["snapshot"]["milestones"][0]["tasks"][0]["title"] == "完成窗口函数练习"

    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1
    assert other_goal_response.status_code == 404
