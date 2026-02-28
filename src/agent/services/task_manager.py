"""In-memory task lifecycle management."""

import uuid
from datetime import datetime, timezone
from typing import Any

from agent.api.schemas import TaskResponse, TaskStatus


class TaskManager:
    """Manages agent task state in memory."""

    def __init__(self):
        self._tasks: dict[str, TaskResponse] = {}

    def create_task(self, instruction: str) -> TaskResponse:
        task_id = uuid.uuid4().hex[:12]
        task = TaskResponse(
            task_id=task_id,
            status=TaskStatus.PENDING,
            instruction=instruction,
            created_at=datetime.now(timezone.utc),
        )
        self._tasks[task_id] = task
        return task

    def get_task(self, task_id: str) -> TaskResponse | None:
        return self._tasks.get(task_id)

    def list_tasks(self) -> list[TaskResponse]:
        return list(self._tasks.values())

    def mark_running(self, task_id: str) -> None:
        task = self._tasks.get(task_id)
        if task:
            task.status = TaskStatus.RUNNING

    def mark_completed(self, task_id: str, result: dict[str, Any]) -> None:
        task = self._tasks.get(task_id)
        if task:
            task.status = TaskStatus.COMPLETED
            task.result = result
            task.completed_at = datetime.now(timezone.utc)

    def mark_failed(self, task_id: str, error: str) -> None:
        task = self._tasks.get(task_id)
        if task:
            task.status = TaskStatus.FAILED
            task.error = error
            task.completed_at = datetime.now(timezone.utc)

    def add_step(self, task_id: str, step: dict[str, Any]) -> None:
        task = self._tasks.get(task_id)
        if task:
            task.steps.append(step)


task_manager = TaskManager()
