from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import UserPublic

router = APIRouter(prefix="/api/v1", tags=["Users"])


@router.get(
    "/me",
    response_model=UserPublic,
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user
