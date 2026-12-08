from collections.abc import AsyncIterator

from fastapi.testclient import TestClient

from app.db.session import get_database
from app.dependencies.rate_limit import get_login_rate_limiter
from app.main import app
from app.services.rate_limit import RateLimitDecision


class DenyingRateLimiter:
    async def check(self, *, email: str, ip_address: str | None) -> RateLimitDecision:
        assert email == "limited@example.com"
        return RateLimitDecision(
            allowed=False,
            retry_after_seconds=42,
        )


async def override_database() -> AsyncIterator[object]:
    yield object()


def test_login_returns_429_when_rate_limited(client: TestClient) -> None:
    def override_rate_limiter() -> DenyingRateLimiter:
        return DenyingRateLimiter()
    
    app.dependency_overrides[get_database] = override_database
    app.dependency_overrides[get_login_rate_limiter] = override_rate_limiter

    try:
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "limited@example.com",
                "password": "some-password",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "42"
    assert response.json()["error"]["message"] == "登录尝试过多，请稍后再试"
