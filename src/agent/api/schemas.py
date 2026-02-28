"""Pydantic request/response models for the API."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskCreate(BaseModel):
    """Request body for creating a new agent task."""

    instruction: str = Field(
        ..., description="Natural language instruction for the dbt dev agent"
    )


class TaskResponse(BaseModel):
    """Response for a single task."""

    task_id: str
    status: TaskStatus
    instruction: str
    created_at: datetime
    completed_at: datetime | None = None
    steps: list[dict[str, Any]] = Field(default_factory=list)
    result: dict[str, Any] | None = None
    error: str | None = None


class TaskListResponse(BaseModel):
    """Response for listing tasks."""

    tasks: list[TaskResponse]


class StepEvent(BaseModel):
    """A single agent step event for SSE streaming."""

    event: str  # "tool_call", "tool_result", "agent_message", "done", "error"
    data: dict[str, Any]
