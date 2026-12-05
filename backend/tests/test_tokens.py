from uuid import uuid4

from app.services.tokens import (
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    hash_token,
)


def test_access_token_contains_user_and_session() -> None:
    user_id = uuid4()
    session_id = uuid4()

    token, expires_at = create_access_token(
        user_id=user_id,
        session_id=session_id,
    )
    payload = decode_access_token(token)

    assert payload["sub"] == str(user_id)
    assert payload["sid"] == str(session_id)
    assert payload["type"] == "access"
    assert payload["exp"] == int(expires_at.timestamp())


def test_opaque_tokens_are_unique_and_hashable() -> None:
    first = generate_opaque_token()
    second = generate_opaque_token()

    assert first != second
    assert len(hash_token(first)) == 64
