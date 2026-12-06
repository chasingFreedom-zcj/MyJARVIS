from fastapi.testclient import TestClient


def test_me_requires_cookie(client: TestClient) -> None:
    response = client.get("/api/v1/me")

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "认证无效或已过期"
