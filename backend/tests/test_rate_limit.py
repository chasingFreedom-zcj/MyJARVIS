import os
from uuid import uuid4

import pytest
from redis.asyncio import Redis

from app.core.config import settings
from app.services.rate_limit import LoginRateLimiter


@pytest.mark.skipif(
    os.getenv("RUN_REDIS_TESTS") != "1",
    reason="set RUN_REDIS_TESTS=1 to run Redis integration tests",
)
async def test_login_rate_limit_counts_and_resets() -> None:
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    email = f"rate-limit-{uuid4().hex}@example.com"
    ip_address = f"198.51.100.{uuid4().int % 200 + 1}"
    limiter = LoginRateLimiter(
        redis,
        email_limit=2,
        ip_limit=3,
        window_seconds=60,
    )

    try:
        await limiter.reset(email=email, ip_address=ip_address)
        await limiter.record_failure(email=email, ip_address=ip_address)
        await limiter.record_failure(email=email, ip_address=ip_address)

        decision = await limiter.check(email=email, ip_address=ip_address)

        assert decision.allowed is False
        assert decision.retry_after_seconds > 0

        await limiter.reset(email=email, ip_address=ip_address)
        decision = await limiter.check(email=email, ip_address=ip_address)

        assert decision.allowed is True
    finally:
        await limiter.reset(email=email, ip_address=ip_address)
        await redis.aclose()
