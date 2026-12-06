from app.dependencies.auth import csrf_token_is_valid
from app.services.auth_context import AuthContext
from app.services.tokens import hash_token


class FakeUser:
    pass


def test_csrf_token_requires_matching_header_and_cookie() -> None:
    raw_token = "csrf-token-value"
    auth_session = type(
        "FakeSession",
        (),
        {"csrf_token_hash": hash_token(raw_token)},
    )()
    context = AuthContext(
        user=FakeUser(),
        auth_session=auth_session,
    )

    assert csrf_token_is_valid(context, raw_token, raw_token)
    assert not csrf_token_is_valid(context, raw_token, "different")
    assert not csrf_token_is_valid(context, None, raw_token)
