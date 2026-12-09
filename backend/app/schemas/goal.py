from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.models import GoalStatus


class GoalCreate(BaseModel):
    domain: str = Field(min_length=2, max_length=64)
    title: str = Field(min_length=1, max_length=200)
    desired_outcome: str = Field(min_length=1, max_length=5000)
    constraints: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    start_date: date | None = None
    deadline: date | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("domain")
    @classmethod
    def normalize_domain(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("领域不能为空")
        if not normalized[0].isalpha():
            raise ValueError("领域必须以字母开头")
        if not all(character.isalnum() or character == "_" for character in normalized):
            raise ValueError("领域只能包含小写字母、数字和下划线")
        return normalized

    @field_validator("title", "desired_outcome")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("内容不能为空")
        return normalized

    @model_validator(mode="after")
    def validate_data_order(self):
        if (
            self.start_date is not None
            and self.deadline is not None
            and self.deadline < self.start_date
        ):
            raise ValueError("截止日期不能早于开始日期")
        return self


class GoalUpdate(BaseModel):
    domain: str | None = Field(default=None, min_length=1, max_length=64)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    desired_outcome: str | None = Field(default=None, min_length=1, max_length=5000)
    constraints: dict[str, Any] | None = None
    context: dict[str, Any] | None = None
    start_date: date | None = None
    deadline: date | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator(
        "domain",
        "title",
        "desired_outcome",
        "constraints",
        "context",
    )
    @classmethod
    def reject_null_for_required_fields(cls, value):
        if value is None:
            raise ValueError("该字段不能设置为null")
        return value


class GoalResponse(BaseModel):
    id: UUID
    user_id: UUID
    domain: str
    title: str
    desired_outcome: str
    constraints: dict[str, Any]
    context: dict[str, Any]
    start_date: date | None
    deadline: date | None
    status: GoalStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GoalListResponse(BaseModel):
    total: int
    items: list[GoalResponse]
