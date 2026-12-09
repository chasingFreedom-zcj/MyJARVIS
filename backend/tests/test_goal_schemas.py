import pytest
from pydantic import ValidationError

from app.schemas.goal import GoalCreate


def test_goal_create_normalizes_domain() -> None:
    data = GoalCreate(
        domain="  Job_Search  ",
        title="求职目标",
        desired_outcome="找到工作",
    )

    assert data.domain == "job_search"


def test_goal_create_rejects_invalid_date_order() -> None:
    with pytest.raises(ValidationError):
        GoalCreate(
            domain="learning",
            title="学习目标",
            desired_outcome="完成学习",
            start_date="2026-12-10",
            deadline="2026-12-01",
        )


def test_goal_create_rejects_user_id() -> None:
    with pytest.raises(ValidationError):
        GoalCreate(
            user_id="00000000-0000-0000-0000-000000000000",
            domain="learning",
            title="学习目标",
            desired_outcome="完成学习",
        )
