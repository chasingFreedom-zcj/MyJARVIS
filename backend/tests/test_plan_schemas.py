import pytest
from pydantic import ValidationError

from app.schemas.plan import PlanCreate


def test_plan_create_accepts_nested_structure() -> None:
    data = PlanCreate(
        title="八周准备计划",
        milestones=[
            {
                "title": "完成 SQL 基础",
                "success_criteria": "完成三个独立查询",
                "tasks": [
                    {
                        "title": "完成窗口函数练习",
                        "completion_criteria": "独立写出三个查询",
                    }
                ],
            }
        ],
    )

    assert data.milestones[0].tasks[0].title == "完成窗口函数练习"


def test_plan_create_rejects_user_id() -> None:
    with pytest.raises(ValidationError):
        PlanCreate(
            user_id="00000000-0000-0000-0000-000000000000",
            title="计划",
        )
