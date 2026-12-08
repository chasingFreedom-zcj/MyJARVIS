from fastapi import Depends
from redis.asyncio import Redis

from app.dependencies.redis import get_redis
from app.services.rate_limit import LoginRateLimiter


def get_login_rate_limiter(
    redis: Redis = Depends(get_redis),
) -> LoginRateLimiter:
    return LoginRateLimiter(redis)
