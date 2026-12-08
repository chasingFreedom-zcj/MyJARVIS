from redis.asyncio import Redis

from app.core.config import settings


def create_redis_client() -> Redis:
    return Redis.from_url(
        settings.redis_url,
        decode_response=True,
        socket_connect_timeout=2,
        socket_timeout=2,
        health_check_interval=30,
    )
