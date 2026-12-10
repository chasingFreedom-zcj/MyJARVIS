from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.plan import (
    PlanCreate,
    PlanDetailResponse,
    PlanDraftCreatedResponse,
    PlanListResponse,
    PlanVersionListResponse,
    PlanVersionResponse,
)
from app.services.plan import (
    GoalDoesNotAcceptPlansError,
    create_plan_draft,
    get_plan_detail,
    get_plan_version,
    list_plan_versions,
    list_plans_for_goal,
)

router = APIRouter(prefix="/api/v1", tags=["Plans"])


@router.post(
    "/goals/{goal_id}/plans",
    response_model=PlanDraftCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_plan(
    goal_id: UUID,
    data: PlanCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    try:
        created = await create_plan_draft(
            db,
            current_user.id,
            goal_id,
            data,
        )
    except GoalDoesNotAcceptPlansError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="当前目标不能创建计划",
        ) from exc

    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="目标不存在",
        )

    plan, version = created
    await db.commit()
    await db.refresh(plan)
    await db.refresh(version)

    return PlanDraftCreatedResponse(
        plan=plan,
        version=version,
    )


@router.get(
    "/goals/{goal_id}/plans",
    response_model=PlanListResponse,
)
async def get_plans(
    goal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    result = await list_plans_for_goal(
        db,
        current_user.id,
        goal_id,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="目标不存在",
        )

    items, total = result
    return PlanListResponse(total=total, items=items)


@router.get(
    "/plans/{plan_id}",
    response_model=PlanDetailResponse,
)
async def get_plan(
    plan_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    result = await get_plan_detail(
        db,
        current_user.id,
        plan_id,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="计划不存在",
        )

    plan, current_version = result
    return PlanDetailResponse(
        plan=plan,
        current_version=current_version,
    )


@router.get(
    "/plans/{plan_id}/versions",
    response_model=PlanVersionListResponse,
)
async def get_plan_versions(
    plan_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    result = await list_plan_versions(
        db,
        current_user.id,
        plan_id,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="计划不存在",
        )

    items, total = result
    return PlanVersionListResponse(total=total, items=items)


@router.get(
    "/plans/{plan_id}/versions/{version_id}",
    response_model=PlanVersionResponse,
)
async def get_plan_version_detail(
    plan_id: UUID,
    version_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    version = await get_plan_version(
        db,
        current_user.id,
        plan_id,
        version_id,
    )
    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="计划版本不存在",
        )
    return version
