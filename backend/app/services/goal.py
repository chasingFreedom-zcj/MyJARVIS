from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.follow_up_schedule import (
    FollowUpSchedule,
    FollowUpScheduleStatus,
)
from app.models.goal import Goal, GoalStatus
from app.models.plan import Plan, PlanStatus
from app.models.task import Task, TaskStatus
from app.schemas.goal import GoalCreate, GoalUpdate


class GoalDateRangeError(ValueError):
    pass


class GoalTransitionError(ValueError):
    pass


class GoalHasOpenTasksError(ValueError):
    pass


_ALLOWED_GOAL_TRANSITIONS = {
    GoalStatus.PAUSED: {GoalStatus.ACTIVE},
    GoalStatus.ACTIVE: {GoalStatus.PAUSED},
    GoalStatus.COMPLETED: {GoalStatus.ACTIVE, GoalStatus.PAUSED},
    GoalStatus.CANCELLED: {GoalStatus.ACTIVE, GoalStatus.PAUSED},
}


async def list_goals(
    db: AsyncSession,
    user_id: UUID,
    *,
    status: GoalStatus | None = None,
    offset: int = 0,
    limit: int = 20,
) -> tuple[list[Goal], int]:
    filters = [Goal.user_id == user_id]
    if status is not None:
        filters.append(Goal.status == status)

    total = await db.scalar(select(func.count()).select_from(Goal).where(*filters))
    result = await db.execute(
        select(Goal).where(*filters).order_by(Goal.created_at.desc()).offset(offset).limit(limit)
    )
    return list(result.scalars().all()), int(total or 0)


async def get_goal(
    db: AsyncSession,
    user_id: UUID,
    goal_id: UUID,
) -> Goal | None:
    return await db.scalar(
        select(Goal).where(
            Goal.id == goal_id,
            Goal.user_id == user_id,
        )
    )


async def create_goal(
    db: AsyncSession,
    user_id: UUID,
    data: GoalCreate,
) -> Goal:
    goal = Goal(
        id=uuid4(),
        user_id=user_id,
        **data.model_dump(),
    )
    db.add(goal)
    await db.flush()
    return goal


async def update_goal(
    db: AsyncSession,
    user_id: UUID,
    goal_id: UUID,
    data: GoalUpdate,
) -> Goal | None:
    goal = await get_goal(db, user_id, goal_id)
    if goal is None:
        return None

    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(goal, field, value)

    if (
        goal.start_date is not None
        and goal.deadline is not None
        and goal.deadline < goal.start_date
    ):
        raise GoalDateRangeError

    await db.flush()
    return goal


async def _count_open_tasks(
    db: AsyncSession,
    user_id: UUID,
    goal_id: UUID,
) -> int:
    count = await db.scalar(
        select(func.count())
        .select_from(Task)
        .join(
            Plan,
            and_(
                Task.plan_id == Plan.id,
                Task.user_id == user_id,
            ),
        )
        .where(
            Plan.user_id == user_id,
            Plan.goal_id == goal_id,
            Plan.status.in_([PlanStatus.ACTIVE, PlanStatus.PAUSED]),
            Task.status.not_in([TaskStatus.DONE, TaskStatus.CANCELLED]),
        )
    )
    return int(count or 0)


async def _pause_related_plan_works(
    db: AsyncSession,
    user_id: UUID,
    goal_id: UUID,
) -> None:
    await db.execute(
        update(Plan)
        .where(
            Plan.user_id == user_id,
            Plan.goal_id == goal_id,
            Plan.status == PlanStatus.ACTIVE,
        )
        .values(
            status=PlanStatus.PAUSED,
            updated_at=func.now(),
        )
    )

    plan_ids = select(Plan.id).where(
        Plan.user_id == user_id,
        Plan.goal_id == goal_id,
    )

    await db.execute(
        update(FollowUpSchedule)
        .where(
            FollowUpSchedule.user_id == user_id,
            FollowUpSchedule.plan_id.in_(plan_ids),
            FollowUpSchedule.status == FollowUpScheduleStatus.ACTIVE,
        )
        .values(
            status=FollowUpScheduleStatus.PAUSED,
            updated_at=func.now(),
        )
    )


async def _finish_related_plan_work(
    db: AsyncSession,
    user_id: UUID,
    goal_id: UUID,
    goal_status: GoalStatus,
) -> None:
    plan_status = (
        PlanStatus.COMPLETED if goal_status == GoalStatus.COMPLETED else PlanStatus.CANCELLED
    )
    schedule_status = (
        FollowUpScheduleStatus.COMPLETED
        if goal_status == GoalStatus.COMPLETED
        else FollowUpScheduleStatus.CANCELLED
    )
    plan_ids = select(Plan.id).where(
        Plan.user_id == user_id,
        Plan.goal_id == goal_id,
    )

    await db.execute(
        update(Plan)
        .where(
            Plan.user_id == user_id,
            Plan.goal_id == goal_id,
            Plan.status.in_(
                [
                    PlanStatus.DRAFT,
                    PlanStatus.ACTIVE,
                    PlanStatus.PAUSED,
                ]
            ),
        )
        .values(
            status=plan_status,
            updated_at=func.now(),
        )
    )
    await db.execute(
        update(FollowUpSchedule)
        .where(
            FollowUpSchedule.user_id == user_id,
            FollowUpSchedule.plan_id.in_(plan_ids),
            FollowUpSchedule.status.in_(
                [
                    FollowUpScheduleStatus.ACTIVE,
                    FollowUpScheduleStatus.PAUSED,
                ]
            ),
        )
        .values(
            status=schedule_status,
            updated_at=func.now(),
        )
    )


async def transition_goal(
    db: AsyncSession,
    user_id: UUID,
    goal_id: UUID,
    target_status: GoalStatus,
) -> Goal | None:
    goal = await db.scalar(
        select(Goal)
        .where(
            Goal.id == goal_id,
            Goal.user_id == user_id,
        )
        .with_for_update()
    )
    if goal is None:
        return None

    if goal.status == target_status:
        return goal

    allowed_from = _ALLOWED_GOAL_TRANSITIONS[target_status]
    if goal.status not in allowed_from:
        raise GoalTransitionError

    if target_status == GoalStatus.COMPLETED and await _count_open_tasks(db, user_id, goal_id) > 0:
        raise GoalHasOpenTasksError

    if target_status == GoalStatus.PAUSED:
        await _pause_related_plan_works(db, user_id, goal_id)
    elif target_status in {GoalStatus.COMPLETED, GoalStatus.CANCELLED}:
        await _finish_related_plan_work(
            db,
            user_id,
            goal_id,
            target_status,
        )

    goal.status = target_status
    goal.updated_at = datetime.now(UTC)
    await db.flush()
    return goal
