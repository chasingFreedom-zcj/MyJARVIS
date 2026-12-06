from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.models.user import User
from app.services.auth_context import (
    InvalidAccessTokenError,
    resolve_current_user,
)
from app.services.tokens import ACCESS_COOKIE_NAME


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_database),
) -> User:
    access_token = request.cookies.get(ACCESS_COOKIE_NAME)
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证无效或已过期",
        )

    try:
        return await resolve_current_user(db, access_token)
    except InvalidAccessTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证无效或已过期",
        ) from exc
