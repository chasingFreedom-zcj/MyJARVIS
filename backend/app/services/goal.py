from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.goal import Goal, GoalStatus
from app.schemas.goal import GoalCreate, GoalUpdate


class GoalDateRangeError(ValueError):
    pass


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
