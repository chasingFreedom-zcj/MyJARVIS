import hmac

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.models.user import User
from app.services.auth_context import (
    AuthContext,
    InvalidAccessTokenError,
    resolve_auth_context,
)
from app.services.tokens import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    hash_token,
)


async def get_current_auth_context(
    request: Request,
    db: AsyncSession = Depends(get_database),
) -> AuthContext:
    access_token = request.cookies.get(ACCESS_COOKIE_NAME)
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证无效或已过期",
        )

    try:
        return await resolve_auth_context(db, access_token)
    except InvalidAccessTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证无效或已过期",
        ) from exc


async def get_current_user(
    context: AuthContext = Depends(get_current_auth_context),
) -> User:
    return context.user


def csrf_token_is_valid(
    context: AuthContext,
    header_token: str | None,
    cookie_token: str | None,
) -> bool:
    if not header_token or not cookie_token:
        return False

    if not hmac.compare_digest(header_token, cookie_token):
        return False

    expected_hash = context.auth_session.csrf_token_hash
    if not expected_hash:
        return False

    return hmac.compare_digest(hash_token(header_token), expected_hash)


async def require_csrf(
    request: Request,
    context: AuthContext = Depends(get_current_auth_context),
) -> AuthContext:
    header_token = request.headers.get("x-csrf-token")
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME)

    if not csrf_token_is_valid(context, header_token, cookie_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF 校验失败",
        )

    return context
