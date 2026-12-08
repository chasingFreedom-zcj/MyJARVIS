from dataclasses import dataclass

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings
from app.services.tokens import hash_identifier

_RECORD_FAILURE_SCRIPT = """
local email_count = redis.call('INCR', KEYS[1])
if email_count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end

local ip_count = redis.call('INCR', KEYS[2])
if ip_count == 1 then
    redis.call('EXPIRE', KEYS[2], ARGV[1])
end

return {email_count, ip_count}
"""


class RateLimitUnavailableError(Exception):
    pass


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    retry_after_seconds: int = 0


class LoginRateLimiter:
    def __init__(
        self,
        redis: Redis,
        *,
        email_limit: int | None = None,
        ip_limit: int | None = None,
        window_seconds: int | None = None,
    ) -> None:
        self.redis = redis
        self.email_limit = (
            email_limit if email_limit is not None else settings.login_rate_limit_email_attempts
        )
        self.ip_limit = ip_limit if ip_limit is not None else settings.login_rate_limit_ip_attempts
        self.window_seconds = (
            window_seconds
            if window_seconds is not None
            else settings.login_rate_limit_window_seconds
        )
        self._record_failure_script = redis.register_script(_RECORD_FAILURE_SCRIPT)

    async def check(
        self,
        *,
        email: str,
        ip_address: str | None,
    ) -> RateLimitDecision:
        email_key, ip_key = self._keys(email, ip_address)

        try:
            async with self.redis.pipeline(transaction=False) as pipeline:
                pipeline.get(email_key)
                pipeline.ttl(email_key)
                pipeline.get(ip_key)
                pipeline.ttl(ip_key)
                values = await pipeline.execute()
        except RedisError as exc:
            raise RateLimitUnavailableError from exc

        email_count = int(values[0] or 0)
        email_ttl = int(values[1])
        ip_count = int(values[2] or 0)
        ip_ttl = int(values[3])

        if email_count >= self.email_limit:
            return RateLimitDecision(
                allowed=False,
                retry_after_seconds=max(email_ttl, 1),
            )

        if ip_count >= self.ip_limit:
            return RateLimitDecision(
                allowed=False,
                retry_after_seconds=max(ip_ttl, 1),
            )

        return RateLimitDecision(allowed=True)

    async def record_failure(
        self,
        *,
        email: str,
        ip_address: str | None,
    ) -> None:
        email_key, ip_key = self._keys(email, ip_address)

        try:
            await self._record_failure_script(
                keys=[email_key, ip_key],
                args=[self.window_seconds],
            )
        except RedisError as exc:
            raise RateLimitUnavailableError from exc

    async def reset(self, *, email: str, ip_address: str | None) -> None:
        email_key, ip_key = self._keys(email, ip_address)

        try:
            await self.redis.delete(email_key, ip_key)
        except RedisError as exc:
            raise RateLimitUnavailableError from exc

    def _keys(
        self,
        email: str,
        ip_address: str | None,
    ) -> tuple[str, str]:
        email_hash = hash_identifier(email.strip().lower())
        ip_hash = hash_identifier(ip_address or "unknown-ip")

        return (
            f"rate_limit:login:email:{email_hash}",
            f"rate_limit:login:ip:{ip_hash}",
        )
