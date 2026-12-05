from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.models.profile import UserProfile
from app.models.user import User
from app.schemas.auth import RegisterRequest
from app.services.passwords import hash_password


class EmailAlreadyRegisteredError(Exception):
    pass


async def register_user_account(
    session: AsyncSession,
    data: RegisterRequest,
) -> User:
    existing_user_id = await session.scalar(select(User.id).where(User.email == data.email))
    if existing_user_id is not None:
        raise EmailAlreadyRegisteredError

    password_hash = await run_in_threadpool(hash_password, data.password)
    user = User(
        id=uuid4(),
        email=data.email,
        password_hash=password_hash,
        display_name=data.display_name,
        timezone=data.timezone,
    )
    profile = UserProfile(user_id=user.id)

    session.add_all([user, profile])
    await session.flush()
    return user
