import pytest
from pydantic import ValidationError

from app.schemas.profile import ProfileUpdate


def test_profile_update_normalizes_text() -> None:
    data = ProfileUpdate(
        headline="  数据分析方向  ",
        summary="   正在准备求职项目。    ",
    )

    assert data.headline == "数据分析方向"
    assert data.summary == "正在准备求职项目。"


def test_profile_update_rejects_user_id() -> None:
    with pytest.raises(ValidationError):
        ProfileUpdate(
            user_id="00000000-0000-0000-0000-000000000000",
            headline="越权字段",
        )
