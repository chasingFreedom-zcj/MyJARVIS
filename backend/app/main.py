from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.db.redis import create_redis_client
from app.db.session import engine
from app.middleware.request_context import RequestContextMiddleware
from app.routers.auth import router as auth_router
from app.routers.goal import router as goal_router
from app.routers.health import router as health_router
from app.routers.me import router as me_router
from app.routers.plan import router as plan_router
from app.routers.profile import router as profile_router

configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = create_redis_client()

    try:
        yield
    finally:
        await app.state.redis.aclose()
        await engine.dispose()


app = FastAPI(
    title="MyJARVIS",
    description="A simple JARVIS API",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(RequestContextMiddleware)
register_exception_handlers(app)


@app.get("/")
async def root():
    return {
        "name": "JARVIS",
        "message": "Hello, I'm JARVIS! Your personal AI assistant.",
    }


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(me_router)
app.include_router(profile_router)
app.include_router(goal_router)
app.include_router(plan_router)
