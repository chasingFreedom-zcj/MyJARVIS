import os

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession
from app.models.goal import Goal
from app.models.plan import Plan
from app.models.user import User
from tests.factories import (
    create_auth_session,
    create_goal,
    create_plan,
    create_user,
)


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_minimal_factories_create_consistent_objects(
    db_session: AsyncSession,
) -> None:
    user = await create_user(db_session)
    auth_session = await create_auth_session(db_session, user)
    goal = await create_goal(db_session, user)
    plan = await create_plan(db_session, user, goal)

    assert await db_session.get(User, user.id) == user
    assert await db_session.get(AuthSession, auth_session.id) == auth_session
    assert await db_session.get(Goal, goal.id) == goal
    assert await db_session.get(Plan, plan.id) == plan
