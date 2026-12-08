import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_database
from app.dependencies.auth import require_csrf
from app.dependencies.rate_limit import get_login_rate_limiter
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    UserPublic,
)
from app.services.auth_context import AuthContext
from app.services.auth_cookies import clear_auth_cookies, set_auth_cookies
from app.services.login import InvalidCredentialsError, authenticate_user
from app.services.logout import revoke_auth_session
from app.services.rate_limit import (
    LoginRateLimiter,
    RateLimitUnavailableError,
)
from app.services.refresh import (
    InvalidCsrfTokenError,
    InvalidRefreshTokenError,
    RefreshTokenReuseError,
    rotate_refresh_token,
)
from app.services.registration import (
    EmailAlreadyRegisteredError,
    register_user_account,
)
from app.services.tokens import (
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_database),
):
    try:
        user = await register_user_account(db, data)
        await db.commit()
    except EmailAlreadyRegisteredError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该邮箱已注册",
        ) from exc
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该邮箱已注册",
        ) from exc

    await db.refresh(user)
    return user


@router.post(
    "/login",
    response_model=LoginResponse,
)
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_database),
    rate_limiter: LoginRateLimiter = Depends(get_login_rate_limiter),
):
    ip_address = request.client.host if request.client else None
    email = str(data.email)

    try:
        decision = await rate_limiter.check(
            email=email,
            ip_address=ip_address,
        )
    except RateLimitUnavailableError as exc:
        logger.exception("login_rate_limit_unavailable")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="登录服务暂时不可用",
        ) from exc

    if not decision.allowed:
        retry_after = max(decision.retry_after_seconds, 1)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="登录尝试过多，请稍后再试",
            headers={"Retry-After": str(retry_after)},
        )

    try:
        result = await authenticate_user(
            db,
            data,
            ip_address=ip_address,
            user_agent=request.headers.get("user-agent"),
        )
        await rate_limiter.reset(
            email=email,
            ip_address=ip_address,
        )
        await db.commit()
    except InvalidCredentialsError as exc:
        await db.rollback()

        try:
            await rate_limiter.record_failure(
                email=email,
                ip_address=ip_address,
            )
        except RateLimitUnavailableError as limit_exc:
            logger.exception("login_rate_limit_unavailable")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="登录服务暂时不可用",
            ) from limit_exc

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误",
        ) from exc
    except RateLimitUnavailableError as exc:
        await db.rollback()
        logger.exception("login_rate_limit_unavailable")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="登录服务暂时不可用",
        ) from exc

    now = datetime.now(UTC)
    set_auth_cookies(
        response,
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        csrf_token=result.csrf_token,
        access_expires_at=result.access_expires_at,
        refresh_expires_at=result.refresh_expires_at,
        now=now,
    )

    return LoginResponse(
        user=result.user,
        access_token_expires_at=result.access_expires_at,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def logout(
    response: Response,
    db: AsyncSession = Depends(get_database),
    context: AuthContext = Depends(require_csrf),
) -> None:
    try:
        await revoke_auth_session(db, context.auth_session)
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    clear_auth_cookies(response)


@router.post(
    "/refresh",
    response_model=LoginResponse,
)
async def refresh(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_database),
):
    refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if not refresh_token:
        clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="刷新会话无效或已过期",
        )

    try:
        result = await rotate_refresh_token(
            db,
            refresh_token=refresh_token,
            csrf_header_token=request.headers.get("x-csrf-token"),
            csrf_cookie_token=request.cookies.get(CSRF_COOKIE_NAME),
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        await db.commit()
    except RefreshTokenReuseError as exc:
        await db.commit()
        clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="检测到刷新令牌重放，会话已撤销",
        ) from exc
    except InvalidCsrfTokenError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF 校验失败",
        ) from exc
    except InvalidRefreshTokenError as exc:
        await db.rollback()
        clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="刷新会话无效或已过期",
        ) from exc

    now = datetime.now(UTC)
    set_auth_cookies(
        response,
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        csrf_token=result.csrf_token,
        access_expires_at=result.access_expires_at,
        refresh_expires_at=result.refresh_expires_at,
        now=now,
    )

    return LoginResponse(
        user=result.user,
        access_token_expires_at=result.access_expires_at,
    )
