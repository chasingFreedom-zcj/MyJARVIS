from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.dependencies.auth import get_current_user
from app.models.goal import GoalStatus
from app.models.user import User
from app.schemas.goal import (
    GoalCreate,
    GoalListResponse,
    GoalResponse,
    GoalUpdate,
)
from app.services.goal import (
    GoalDateRangeError,
    GoalTransitionError,
    create_goal,
    get_goal,
    list_goals,
    transition_goal,
    update_goal,
)

router = APIRouter(prefix="/api/v1/goals", tags=["Goals"])


@router.post(
    "",
    response_model=GoalResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_new_goal(
    data: GoalCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    goal = await create_goal(db, current_user.id, data)
    await db.commit()
    await db.refresh(goal)
    return goal


@router.get(
    "",
    response_model=GoalListResponse,
)
async def get_goals(
    status_filter: GoalStatus | None = Query(default=None, alias="status"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    items, total = await list_goals(
        db,
        current_user.id,
        status=status_filter,
        offset=offset,
        limit=limit,
    )
    return GoalListResponse(total=total, items=items)


@router.get(
    "/{goal_id}",
    response_model=GoalResponse,
)
async def get_goal_detail(
    goal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    goal = await get_goal(db, current_user.id, goal_id)
    if goal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="目标不存在",
        )
    return goal


@router.patch(
    "/{goal_id}",
    response_model=GoalResponse,
)
async def patch_goal(
    goal_id: UUID,
    data: GoalUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    try:
        goal = await update_goal(
            db,
            current_user.id,
            goal_id,
            data,
        )
    except GoalDateRangeError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="截止日期不能早于开始日期",
        ) from exc

    if goal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="目标不存在",
        )

    await db.commit()
    await db.refresh(goal)
    return goal


async def _apply_goal_status(
    goal_id: UUID,
    target_status: GoalStatus,
    current_user: User,
    db: AsyncSession,
):
    try:
        goal = await transition_goal(
            db,
            current_user.id,
            goal_id,
            target_status,
        )
    except GoalTransitionError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="目标仍有未完成任务",
        ) from exc

    if goal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="目标不存在",
        )

    await db.commit()
    await db.refresh(goal)
    return goal


@router.post(
    "/{goal_id}/pause",
    response_model=GoalResponse,
)
async def pause_goal(
    goal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    return await _apply_goal_status(
        goal_id,
        GoalStatus.PAUSED,
        current_user,
        db,
    )


@router.post(
    "/{goal_id}/resume",
    response_model=GoalResponse,
)
async def resume_goal(
    goal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    return await _apply_goal_status(
        goal_id,
        GoalStatus.ACTIVE,
        current_user,
        db,
    )


@router.post(
    "/{goal_id}/complete",
    response_model=GoalResponse,
)
async def complete_goal(
    goal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    return await _apply_goal_status(
        goal_id,
        GoalStatus.COMPLETED,
        current_user,
        db,
    )


@router.post(
    "/{goal_id}/cancel",
    response_model=GoalResponse,
)
async def cancel_goal(
    goal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    return await _apply_goal_status(
        goal_id,
        GoalStatus.CANCELLED,
        current_user,
        db,
    )
