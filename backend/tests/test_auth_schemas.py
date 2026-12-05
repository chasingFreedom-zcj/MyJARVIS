import pytest
from pydantic import ValidationError

from app.schemas.auth import RegisterRequest


def test_register_request_normalizes_email_and_name() -> None:
    request = RegisterRequest(
        email="USER@Example.COM",
        password="a-secure-password",
        display_name=" Alice ",
    )

    assert request.email == "user@example.com"
    assert request.display_name == "Alice"


def test_register_request_rejects_invalid_timezone() -> None:
    with pytest.raises(ValidationError, match="有效的 IANA 时区"):
        RegisterRequest(
            email="user@email.com",
            password="a-secure-password",
            timezone="Asia/Beijing",
        )


def test_register_request_rejects_short_password() -> None:
    with pytest.raises(ValidationError):
        RegisterRequest(
            email="user@example.com",
            password="short",
        )
