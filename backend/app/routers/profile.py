from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.profile import ProfileResponse, ProfileUpdate
from app.services.profile import get_or_create_profile, update_profile

router = APIRouter(prefix="/api/v1/me", tags=["Profile"])


@router.get(
    "/profile",
    response_model=ProfileResponse,
)
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    profile, created = await get_or_create_profile(db, current_user.id)

    if created:
        await db.commit()
        await db.refresh(profile)

    return profile


@router.patch(
    "/profile",
    response_model=ProfileResponse,
)
async def patch_profile(
    data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database),
):
    profile = await update_profile(
        db,
        current_user.id,
        data,
    )
    await db.commit()
    await db.refresh(profile)
    return profile
