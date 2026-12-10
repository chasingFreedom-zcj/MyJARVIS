from datetime import UTC, datetime, timedelta
from secrets import token_hex
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession
from app.models.follow_up_schedule import FollowUpSchedule
from app.models.goal import Goal
from app.models.plan import Plan
from app.models.profile import UserProfile
from app.models.task import Task
from app.models.user import User
from app.services.tokens import hash_token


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
    refresh_token: str | None = None,
    csrf_token: str | None = None,
) -> AuthSession:
    raw_refresh_token = refresh_token or token_hex(32)
    raw_csrf_token = csrf_token or token_hex(32)

    auth_session = AuthSession(
        id=uuid4(),
        user_id=user.id,
        refresh_token_hash=hash_token(raw_refresh_token),
        csrf_token_hash=hash_token(raw_csrf_token),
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


async def create_profile(
    session: AsyncSession,
    user: User,
    *,
    headline: str | None = None,
    summary: str | None = None,
) -> UserProfile:
    profile = UserProfile(
        user_id=user.id,
        headline=headline,
        summary=summary,
    )
    session.add(profile)
    await session.flush()
    return profile


async def create_task(
    session: AsyncSession,
    user: User,
    plan: Plan,
    *,
    title: str = "测试任务",
    status: str = "todo",
    progress: int = 0,
) -> Task:
    if status == "todo":
        progress = 0
    elif status == "done":
        progress = 100

    task = Task(
        id=uuid4(),
        user_id=user.id,
        plan_id=plan.id,
        milestone_id=None,
        title=title,
        completion_criteria="完成结果可以独立验证",
        estimated_minutes=None,
        progress=progress,
        status=status,
    )
    session.add(task)
    await session.flush()
    return task


async def create_follow_up_schedule(
    session: AsyncSession,
    user: User,
    plan: Plan,
    *,
    status: str = "paused",
) -> FollowUpSchedule:
    schedule = FollowUpSchedule(
        id=uuid4(),
        user_id=user.id,
        plan_id=plan.id,
        name="测试跟进安排",
        timezone="Asia/Shanghai",
        cadence={
            "kind": "daily",
            "local": "20:00",
        },
        preferred_channel="web_push",
        fallback_channels=["email"],
        quiet_hours={
            "start": "22:30",
            "end": "7:30",
        },
        status=status,
        next_due_at=(datetime.now(UTC) + timedelta(hours=1) if status == "active" else None),
    )
    session.add(schedule)
    await session.flush()
    return schedule
