import os
from collections.abc import AsyncGenerator, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://myjarvis:myjarvis_dev@127.0.0.1:5432/myjarvis",
)
os.environ.setdefault(
    "REDIS_URL",
    "redis://127.0.0.1:6379/0",
)


os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-only-jwt-secret-that-is-not-used-outside-tests",
)

from app.db.session import AsyncSessionLocal, engine
from app.main import app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        transaction = await session.begin()
        try:
            yield session
        finally:
            try:
                await transaction.rollback()
            finally:
                await engine.dispose()
