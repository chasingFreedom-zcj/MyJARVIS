from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.goal import Goal, GoalStatus
from app.models.plan import Plan, PlanStatus
from app.models.plan_version import (
    PlanVersion,
    PlanVersionChangeType,
    PlanVersionCreatedBy,
    PlanVersionStatus,
)
from app.schemas.plan import PlanCreate


class GoalDoesNotAcceptPlansError(ValueError):
    pass


def _build_plan_snapshot(data: PlanCreate) -> dict[str, Any]:
    milestones: list[dict[str, Any]] = []

    for sequence, milestone in enumerate(data.milestones):
        tasks: list[dict[str, Any]] = []
        for task in milestone.tasks:
            tasks.append(
                {
                    "id": str(uuid4()),
                    **task.model_dump(mode="json"),
                }
            )

        milestones.append(
            {
                "id": str(uuid4()),
                "sequence": sequence,
                **milestone.model_dump(
                    mode="json",
                    exclude={"tasks"},
                ),
                "tasks": tasks,
            }
        )

    return {
        "plan_title": data.title,
        "milestones": milestones,
    }


async def create_plan_draft(
    db: AsyncSession,
    user_id: UUID,
    goal_id: UUID,
    data: PlanCreate,
) -> tuple[Plan, PlanVersion] | None:
    goal = await db.scalar(
        select(Goal).where(Goal.id == goal_id, Goal.user_id == user_id).with_for_update()
    )
    if goal is None:
        return None

    if goal.status in {
        GoalStatus.COMPLETED,
        GoalStatus.CANCELLED,
    }:
        raise GoalDoesNotAcceptPlansError

    plan = Plan(
        id=uuid4(),
        user_id=user_id,
        goal_id=goal.id,
        title=data.title,
        status=PlanStatus.DRAFT,
    )
    version = PlanVersion(
        id=uuid4(),
        user_id=user_id,
        plan_id=plan.id,
        version_number=1,
        snapshot=_build_plan_snapshot(data),
        change_type=PlanVersionChangeType.INITIAL,
        created_by=PlanVersionCreatedBy.USER,
        status=PlanVersionStatus.DRAFT,
    )

    db.add_all([plan, version])
    await db.flush()
    return plan, version


async def list_plans_for_goal(
    db: AsyncSession,
    user_id: UUID,
    goal_id: UUID,
) -> tuple[list[Plan], int] | None:
    goal_id_result = await db.scalar(
        select(Goal.id).where(
            Goal.id == goal_id,
            Goal.user_id == user_id,
        )
    )
    if goal_id_result is None:
        return None

    filters = [
        Plan.user_id == user_id,
        Plan.goal_id == goal_id,
    ]
    total = await db.scalar(select(func.count()).select_from(Plan).where(*filters))
    result = await db.execute(select(Plan).where(*filters).order_by(Plan.created_at.desc()))
    return list(result.scalars().all()), int(total or 0)
