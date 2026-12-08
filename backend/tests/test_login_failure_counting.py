from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.db.session import get_database
from app.dependencies.rate_limit import get_login_rate_limiter
from app.main import app
from app.routers import auth as auth_router
from app.services.rate_limit import RateLimitDecision


class RecordingRateLimiter:
    def __init__(self) -> None:
        self.failures: list[tuple[str, str | None]] = []

    async def check(self, *, email: str, ip_address: str | None) -> RateLimitDecision:
        return RateLimitDecision(allowed=True)

    async def record_failure(self, *, email: str, ip_address: str | None) -> None:
        self.failures.append((email, ip_address))

    async def reset(self, *, email: str, ip_address: str | None) -> None:
        return None


def test_invalid_credentials_increment_rate_limit(
    client: TestClient,
    monkeypatch,
) -> None:
    rate_limiter = RecordingRateLimiter()
    db = AsyncMock()

    async def override_database() -> AsyncIterator[AsyncMock]:
        yield db

    async def invalid_credentials(*args, **kwargs):
        raise auth_router.InvalidCredentialsError

    monkeypatch.setattr(auth_router, "authenticate_user", invalid_credentials)
    app.dependency_overrides[get_database] = override_database
    app.dependency_overrides[get_login_rate_limiter] = lambda: rate_limiter

    try:
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "wrong@example.com",
                "password": "wrong-password",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
    assert rate_limiter.failures
    assert rate_limiter.failures[0][0] == "wrong@example.com"
    db.rollback.assert_awaited_once()
