from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.plan import PlanStatus
from app.models.plan_version import (
    PlanVersionChangeType,
    PlanVersionCreatedBy,
    PlanVersionStatus,
)


class PlanTaskDraft(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    completion_criteria: str = Field(min_length=1, max_length=5000)
    estimated_minutes: int | None = Field(default=None, gt=0)
    due_at: datetime | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", "completion_criteria")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("内容不能为空")
        return normalized


class PlanMilestoneDraft(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    success_criteria: str = Field(min_length=1, max_length=5000)
    target_date: date | None = None
    tasks: list[PlanTaskDraft] = Field(default_factory=list)

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", "success_criteria")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("内容不能为空")
        return normalized


class PlanCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    milestones: list[PlanMilestoneDraft] = Field(default_factory=list)

    model_config = ConfigDict(extra="forbid")

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("计划标题不能为空")
        return normalized


class PlanResponse(BaseModel):
    id: UUID
    user_id: UUID
    goal_id: UUID
    title: str
    status: PlanStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PlanVersionResponse(BaseModel):
    id: UUID
    user_id: UUID
    plan_id: UUID
    base_version_id: UUID | None
    version_number: int
    snapshot: dict[str, Any]
    change_type: PlanVersionChangeType
    change_reason: str | None
    created_by: PlanVersionCreatedBy
    status: PlanVersionStatus
    confirmed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PlanDraftCreatedResponse(BaseModel):
    plan: PlanResponse
    version: PlanVersionResponse


class PlanListResponse(BaseModel):
    total: int
    items: list[PlanResponse]


class PlanVersionSummaryResponse(BaseModel):
    id: UUID
    version_number: int
    change_type: PlanVersionChangeType
    created_by: PlanVersionCreatedBy
    status: PlanVersionStatus
    confirmed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PlanDetailResponse(BaseModel):
    plan: PlanResponse
    current_version: PlanVersionSummaryResponse | None


class PlanVersionListResponse(BaseModel):
    total: int
    items: list[PlanVersionSummaryResponse]
