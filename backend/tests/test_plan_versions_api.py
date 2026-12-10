import os
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.main import app
from app.schemas.plan import PlanCreate
from app.services.plan import create_plan_draft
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
async def test_plan_detail_and_version_isolation(
    db_session: AsyncSession,
) -> None:
    user_a = await create_user(db_session)
    user_b = await create_user(db_session)
    goal_a = await create_goal(db_session, user_a)
    goal_b = await create_goal(db_session, user_b)

    plan_a, version_a = await create_plan_draft(
        db_session,
        user_a.id,
        goal_a.id,
        PlanCreate(
            title="用户 A 的计划",
            milestones=[],
        ),
    )
    plan_b, version_b = await create_plan_draft(
        db_session,
        user_b.id,
        goal_b.id,
        PlanCreate(
            title="用户 B 的计划",
            milestones=[],
        ),
    )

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

            detail_response = await client.get(f"/api/v1/plans/{plan_a.id}")
            versions_response = await client.get(f"/api/v1/plans/{plan_a.id}/versions")
            version_response = await client.get(
                f"/api/v1/plans/{plan_a.id}/versions/{version_a.id}"
            )
            other_plan_response = await client.get(f"/api/v1/plans/{plan_b.id}")
            other_version_response = await client.get(
                f"/api/v1/plans/{plan_b.id}/versions/{version_b.id}"
            )
    finally:
        app.dependency_overrides.clear()

    assert detail_response.status_code == 200
    assert detail_response.json()["plan"]["id"] == str(plan_a.id)
    assert detail_response.json()["current_version"]["id"] == str(version_a.id)

    assert versions_response.status_code == 200
    assert versions_response.json()["total"] == 1
    assert versions_response.json()["items"][0]["id"] == str(version_a.id)

    assert version_response.status_code == 200
    assert version_response.json()["version_number"] == 1
    assert version_response.json()["snapshot"]["plan_title"] == "用户 A 的计划"

    assert other_plan_response.status_code == 404
    assert other_version_response.status_code == 404
