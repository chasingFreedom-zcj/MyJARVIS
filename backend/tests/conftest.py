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

from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with engine.connect() as connection:
        outer_transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )

        try:
            yield session
        finally:
            await session.close()
            if outer_transaction.is_active:
                await outer_transaction.rollback()

    await engine.dispose()
