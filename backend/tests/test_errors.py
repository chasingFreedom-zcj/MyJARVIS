from fastapi import FastAPI, Query
from fastapi.testclient import TestClient

from app.core.errors import register_exception_handlers
from app.middleware.request_context import RequestContextMiddleware


def test_validation_error_has_consistent_response_shape() -> None:
    test_app = FastAPI()
    test_app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(test_app)

    @test_app.get("/validate")
    async def validate(limit: int = Query(ge=1)) -> dict[str, int]:
        return {"limit": limit}

    with TestClient(test_app) as test_client:
        response = test_client.get("/validate?limit=0")

    assert response.status_code == 422

    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["message"] == "请求参数校验失败"
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]
    assert body["error"]["details"]
