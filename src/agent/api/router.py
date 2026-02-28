"""REST API endpoints for the agent service."""

import asyncio
import json
from typing import Any

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from agent.api.schemas import TaskCreate, TaskListResponse, TaskResponse
from agent.core.agent import run_agent_task
from agent.services.task_manager import task_manager

router = APIRouter()


@router.post("/tasks", response_model=TaskResponse)
async def create_task(body: TaskCreate) -> TaskResponse:
    """Submit a new development task. Runs the agent in the background."""
    task = task_manager.create_task(body.instruction)

    # Run agent in background
    asyncio.create_task(_run_task(task.task_id, body.instruction))

    return task


async def _run_task(task_id: str, instruction: str) -> None:
    """Background coroutine that runs the agent and updates task state."""
    task_manager.mark_running(task_id)
    try:
        result = await run_agent_task(task_id, instruction)
        task_manager.mark_completed(task_id, result)
    except Exception as e:
        task_manager.mark_failed(task_id, str(e))


@router.get("/tasks", response_model=TaskListResponse)
async def list_tasks() -> TaskListResponse:
    """List all tasks."""
    return TaskListResponse(tasks=task_manager.list_tasks())


@router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str) -> TaskResponse:
    """Get task status and results."""
    task = task_manager.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/tasks/{task_id}/stream")
async def stream_task(task_id: str) -> EventSourceResponse:
    """SSE stream of agent steps for a task."""
    task = task_manager.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    async def event_generator():
        last_seen = 0
        while True:
            current_task = task_manager.get_task(task_id)
            if current_task is None:
                break

            # Send any new steps
            steps = current_task.steps[last_seen:]
            for step in steps:
                yield {"event": "step", "data": json.dumps(step)}
                last_seen += 1

            # Check if task is done
            if current_task.status.value in ("completed", "failed"):
                result_data: dict[str, Any] = {
                    "status": current_task.status.value,
                    "result": current_task.result,
                    "error": current_task.error,
                }
                yield {"event": "done", "data": json.dumps(result_data)}
                break

            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())
