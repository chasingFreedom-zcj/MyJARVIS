from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import UserProfile
from app.schemas.profile import ProfileUpdate


async def get_or_create_profile(
    db: AsyncSession,
    user_id: UUID,
) -> tuple[UserProfile, bool]:
    profile = await db.get(UserProfile, user_id)
    if profile is not None:
        return profile, False

    profile = UserProfile(user_id=user_id)
    db.add(profile)
    await db.flush()
    return profile, True


async def update_profile(
    db: AsyncSession,
    user_id: UUID,
    data: ProfileUpdate,
) -> UserProfile:
    profile, _ = await get_or_create_profile(db, user_id)
    changes = data.model_dump(exclude_unset=True)

    if changes:
        for field, value in changes.items():
            setattr(profile, field, value)
        profile.revision += 1
        await db.flush()

    return profile
