import pytest

from app.services.passwords import hash_password, verify_password


def test_hash_password_uses_argon2id() -> None:
    password_hash = hash_password("correct-horse-battery-staple")

    assert password_hash.startswith("$argon2id$")
    assert "correct-horse-battery-staple" not in password_hash


def test_same_password_produces_different_hashed() -> None:
    password = "same-password"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash)
    assert verify_password(password, second_hash)


def test_verify_password_rejects_wrong_password() -> None:
    password_hash = hash_password("correct-password")

    assert verify_password("wrong_password", password_hash) is False


def test_verify_password_rejects_invalid_hash() -> None:
    assert verify_password("password", "not-a-valid-hash") is False


def test_hash_password_rejects_empty_password() -> None:
    with pytest.raises(ValueError, match="密码不能为空"):
        hash_password("")
