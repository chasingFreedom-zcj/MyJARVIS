from datetime import UTC, datetime, timedelta
from secrets import token_hex
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession
from app.models.goal import Goal
from app.models.plan import Plan
from app.models.user import User


async def create_user(
    session: AsyncSession,
    *,
    email: str | None = None,
    password_hash: str = "test-password-hash",
    display_name: str = "测试用户",
    is_email_verified: bool = True,
) -> User:
    user = User(
        id=uuid4(),
        email=(email or f"test-{uuid4().hex}@example.com").strip().lower(),
        password_hash=password_hash,
        display_name=display_name,
        timezone="Asia/Shanghai",
        is_email_verified=is_email_verified,
    )
    session.add(user)
    await session.flush()
    return user


async def create_auth_session(
    session: AsyncSession,
    user: User,
    *,
    status: str = "active",
    expires_at: datetime | None = None,
) -> AuthSession:
    auth_session = AuthSession(
        id=uuid4(),
        user_id=user.id,
        refresh_token_hash=token_hex(32),
        csrf_token_hash=token_hex(32),
        rotation_counter=0,
        status=status,
        device_label="pytest",
        expires_at=expires_at or datetime.now(UTC) + timedelta(hours=1),
        revoked_at=datetime.now(UTC) if status == "revoked" else None,
        revoke_reason="test_revoked" if status == "revoked" else None,
    )
    session.add(auth_session)
    await session.flush()
    return auth_session


async def create_goal(
    session: AsyncSession,
    user: User,
    *,
    domain: str = "learning",
    title: str = "测试目标",
) -> Goal:
    goal = Goal(
        id=uuid4(),
        user_id=user.id,
        domain=domain,
        title=title,
        desired_outcome="得到的可验证结果",
        constraints={},
        context={},
    )
    session.add(goal)
    await session.flush()
    return goal


async def create_plan(
    session: AsyncSession,
    user: User,
    goal: Goal,
    *,
    status: str = "draft",
    title: str = "测试计划",
) -> Plan:
    plan = Plan(
        id=uuid4(),
        user_id=user.id,
        goal_id=goal.id,
        title=title,
        status=status,
    )
    session.add(plan)
    await session.flush()
    return plan
