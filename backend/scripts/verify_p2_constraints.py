import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from app.core.config import settings
from app.models.follow_up_schedule import FollowUpSchedule
from app.models.goal import Goal
from app.models.notification_job import NotificationJob
from app.models.plan import Plan
from app.models.plan_version import PlanVersion
from app.models.profile_fact import ProfileFact
from app.models.task import Task
from app.models.task_dependency import TaskDependency
from app.models.user import User

engine = create_async_engine(settings.database_url, pool_pre_ping=True)

Operation = Callable[[AsyncConnection], Awaitable[None]]


async def make_user(connection: AsyncConnection) -> tuple[UUID, str]:
    user_id = uuid4()
    email = f"constraint-{user_id.hex}@example.com"

    await connection.execute(
        insert(User).values(
            id=user_id,
            email=email,
            password_hash="test-only-password-hash",
            timezone="Asia/Shanghai",
        )
    )
    return user_id, email


async def make_goal(
    connection: AsyncConnection,
    user_id: UUID,
) -> UUID:
    goal_id = uuid4()
    await connection.execute(
        insert(Goal).values(
            id=goal_id,
            user_id=user_id,
            domain="job_search",
            title="约束验收目标",
            desired_outcome="验证数据库不变量",
        )
    )
    return goal_id


async def make_plan(
    connection: AsyncConnection,
    user_id: UUID,
    goal_id: UUID,
    status: str,
) -> UUID:
    plan_id = uuid4()
    await connection.execute(
        insert(Plan).values(
            id=plan_id,
            user_id=user_id,
            goal_id=goal_id,
            title="约束验收计划",
            status=status,
        )
    )
    return plan_id


async def expect_constraint_violation(
    name: str,
    expected_constraint: str,
    operation: Operation,
) -> None:
    async with engine.connect() as connection:
        transaction = await connection.begin()

        try:
            await operation(connection)
        except IntegrityError as exc:
            await transaction.rollback()
            message = str(exc.orig)

            if expected_constraint not in message:
                raise AssertionError(
                    f"{name}: 预期约束 {expected_constraint}，实际错误：{message}"
                ) from exc

            print(f"PASS: {name} [{expected_constraint}]")
            return
        except Exception:
            await transaction.rollback()
            raise
        else:
            await transaction.rollback()
            raise AssertionError(f"{name}: 数据库接受了非法数据")


async def verify_cross_user_plan() -> None:
    async def operation(connection: AsyncConnection) -> None:
        user_a, _ = await make_user(connection)
        user_b, _ = await make_user(connection)
        goal_a = await make_goal(connection, user_a)

        await connection.execute(
            insert(Plan).values(
                id=uuid4(),
                user_id=user_b,
                goal_id=goal_a,
                title="跨用户计划",
                status="draft",
            )
        )

    await expect_constraint_violation(
        "禁止跨用户创建计划",
        "fk_plans_goal_id",
        operation,
    )


async def verify_one_executable_plan_per_goal() -> None:
    async def operation(connection: AsyncConnection) -> None:
        user_id, _ = await make_user(connection)
        goal_id = await make_goal(connection, user_id)

        await make_plan(connection, user_id, goal_id, "active")
        await make_plan(connection, user_id, goal_id, "paused")

    await expect_constraint_violation(
        "同一目标只能有一个 ACTIVE/PAUSED 计划",
        "uq_plans_goal_executable",
        operation,
    )


async def verify_one_active_version_per_plan() -> None:
    async def operation(connection: AsyncConnection) -> None:
        user_id, _ = await make_user(connection)
        goal_id = await make_goal(connection, user_id)
        plan_id = await make_plan(connection, user_id, goal_id, "draft")

        await connection.execute(
            insert(PlanVersion).values(
                id=uuid4(),
                user_id=user_id,
                plan_id=plan_id,
                version_number=1,
                snapshot={"milestones": []},
                status="active",
            )
        )
        await connection.execute(
            insert(PlanVersion).values(
                id=uuid4(),
                user_id=user_id,
                plan_id=plan_id,
                version_number=2,
                snapshot={"milestones": []},
                status="active",
            )
        )

    await expect_constraint_violation(
        "同一计划只能有一个 ACTIVE 版本",
        "uq_plan_versions_active_plan",
        operation,
    )


async def verify_one_confirmed_profile_fact() -> None:
    async def operation(connection: AsyncConnection) -> None:
        user_id, _ = await make_user(connection)

        for _ in range(2):
            await connection.execute(
                insert(ProfileFact).values(
                    id=uuid4(),
                    user_id=user_id,
                    category="availability",
                    key="schedule.weekly_available_minutes",
                    value={"minutes": 480},
                    source_type="user_form",
                    status="confirmed",
                )
            )

    await expect_constraint_violation(
        "同一用户和事实键只能有一个当前确认值",
        "uq_profile_facts_confirmed_key",
        operation,
    )


async def verify_no_self_task_dependency() -> None:
    async def operation(connection: AsyncConnection) -> None:
        user_id, _ = await make_user(connection)
        goal_id = await make_goal(connection, user_id)
        plan_id = await make_plan(connection, user_id, goal_id, "draft")

        task_id = uuid4()
        await connection.execute(
            insert(Task).values(
                id=task_id,
                user_id=user_id,
                plan_id=plan_id,
                milestone_id=None,
                title="普通任务",
                completion_criteria="任务可独立验证完成",
                progress=0,
                status="todo",
            )
        )
        await connection.execute(
            insert(TaskDependency).values(
                id=uuid4(),
                user_id=user_id,
                plan_id=plan_id,
                predecessor_task_id=task_id,
                successor_task_id=task_id,
            )
        )

    await expect_constraint_violation(
        "任务不能依赖自身",
        "ck_task_dependencies_different_tasks",
        operation,
    )


async def verify_notification_job_idempotency() -> None:
    async def operation(connection: AsyncConnection) -> None:
        user_id, _ = await make_user(connection)
        goal_id = await make_goal(connection, user_id)
        plan_id = await make_plan(connection, user_id, goal_id, "draft")

        schedule_id = uuid4()
        await connection.execute(
            insert(FollowUpSchedule).values(
                id=schedule_id,
                user_id=user_id,
                plan_id=plan_id,
                timezone="Asia/Shanghai",
                cadence={"kind": "daily", "local_time": "20:00"},
                preferred_channel="web_push",
                fallback_channels=["email"],
                quiet_hours={},
                status="paused",
            )
        )

        idempotency_key = f"notification-{uuid4().hex}"
        for _ in range(2):
            await connection.execute(
                insert(NotificationJob).values(
                    id=uuid4(),
                    user_id=user_id,
                    schedule_id=schedule_id,
                    plan_id=plan_id,
                    idempotency_key=idempotency_key,
                    payload={"kind": "check_in"},
                    status="pending",
                    scheduled_for=datetime.now(UTC),
                    attempt_count=0,
                )
            )

    await expect_constraint_violation(
        "通知任务幂等键不能重复",
        "uq_notification_jobs_user_idempotency",
        operation,
    )


async def main() -> None:
    await verify_cross_user_plan()
    await verify_one_executable_plan_per_goal()
    await verify_one_active_version_per_plan()
    await verify_one_confirmed_profile_fact()
    await verify_no_self_task_dependency()
    await verify_notification_job_idempotency()

    print("\nAll P2 database constraints passed.")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
