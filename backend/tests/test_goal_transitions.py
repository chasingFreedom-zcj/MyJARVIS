import os
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.follow_up_schedule import (
    FollowUpScheduleStatus,
)
from app.models.goal import GoalStatus
from app.models.plan import PlanStatus
from app.models.task import TaskStatus
from app.services.goal import (
    GoalHasOpenTasksError,
    GoalTransitionError,
    transition_goal,
)
from tests.factories import (
    create_follow_up_schedule,
    create_goal,
    create_plan,
    create_task,
    create_user,
)


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_pause_resume_and_cancel_goal(
    db_session: AsyncSession,
) -> None:
    user = await create_user(db_session)
    goal = await create_goal(db_session, user)
    plan = await create_plan(db_session, user, goal, status="active")
    schedule = await create_follow_up_schedule(
        db_session,
        user,
        plan,
    )
    schedule.status = FollowUpScheduleStatus.ACTIVE
    schedule.next_due_at = datetime.now(UTC) + timedelta(hours=1)
    await db_session.flush()

    paused = await transition_goal(
        db_session,
        user.id,
        goal.id,
        GoalStatus.PAUSED,
    )
    assert paused is not None
    assert paused.status == GoalStatus.PAUSED

    await db_session.refresh(plan)
    await db_session.refresh(schedule)
    assert plan.status == PlanStatus.PAUSED
    assert schedule.status == FollowUpScheduleStatus.PAUSED

    resumed = await transition_goal(
        db_session,
        user.id,
        goal.id,
        GoalStatus.ACTIVE,
    )
    assert resumed is not None
    assert resumed.status == GoalStatus.ACTIVE

    await db_session.refresh(plan)
    assert plan.status == PlanStatus.PAUSED

    cancelled = await transition_goal(
        db_session,
        user.id,
        goal.id,
        GoalStatus.CANCELLED,
    )
    assert cancelled is not None
    assert cancelled.status == GoalStatus.CANCELLED

    await db_session.refresh(plan)
    await db_session.refresh(schedule)
    assert plan.status == PlanStatus.CANCELLED
    assert schedule.status == FollowUpScheduleStatus.CANCELLED

    with pytest.raises(GoalTransitionError):
        await transition_goal(
            db_session,
            user.id,
            goal.id,
            GoalStatus.ACTIVE,
        )


@pytest.mark.skipif(
    os.getenv("RUN_DATABASE_TESTS") != "1",
    reason="set RUN_DATABASE_TESTS=1 to run PostgreSQL integration tests",
)
async def test_goal_completion_requires_all_tasks_finished(
    db_session: AsyncSession,
) -> None:
    user = await create_user(db_session)
    goal = await create_goal(db_session, user)
    plan = await create_plan(db_session, user, goal, status="active")
    task = await create_task(db_session, user, plan)

    with pytest.raises(GoalHasOpenTasksError):
        await transition_goal(
            db_session,
            user.id,
            goal.id,
            GoalStatus.COMPLETED,
        )

    task.status = TaskStatus.DONE
    task.progress = 100
    await db_session.flush()

    completed = await transition_goal(
        db_session,
        user.id,
        goal.id,
        GoalStatus.COMPLETED,
    )
    assert completed is not None
    assert completed.status == GoalStatus.COMPLETED

    await db_session.refresh(plan)
    assert plan.status == PlanStatus.COMPLETED
