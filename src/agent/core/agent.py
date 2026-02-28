"""LangGraph ReAct agent construction and execution."""

import json
import logging
from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import create_react_agent

from agent.config import settings
from agent.core.prompts import SYSTEM_PROMPT
from agent.core.tools.file_tools import file_tools
from agent.core.tools.report_tools import report_tools
from agent.sandbox.manager import get_mcp_url, sandbox_manager
from agent.services.task_manager import task_manager

logger = logging.getLogger(__name__)


async def build_agent(mcp_url: str | None = None):
    """Build a LangGraph ReAct agent with MCP + local tools.

    Args:
        mcp_url: Override MCP server URL (used for sandbox mode).

    Returns:
        Tuple of (agent, mcp_client) — caller must manage client lifecycle.
    """
    url = mcp_url or settings.mcp_url

    client = MultiServerMCPClient(
        {"dbt": {"url": url, "transport": "streamable_http"}}
    )
    mcp_tools = await client.get_tools()

    all_tools = mcp_tools + file_tools + report_tools

    model = f"anthropic:{settings.llm_model}"
    agent = create_react_agent(
        model=model,
        tools=all_tools,
        checkpointer=InMemorySaver(),
        prompt=SYSTEM_PROMPT,
    )
    return agent, client


async def run_agent_task(task_id: str, instruction: str) -> dict[str, Any]:
    """Run the agent on a task and collect results.

    Args:
        task_id: Unique task identifier.
        instruction: Natural language instruction for the agent.

    Returns:
        The agent's final result dictionary.
    """
    mcp_url = await get_mcp_url(task_id)
    agent, client = await build_agent(mcp_url)

    config = {"configurable": {"thread_id": task_id}}
    result: dict[str, Any] = {}

    try:
        async for event in agent.astream(
            {"messages": {"role": "user", "content": instruction}},
            config,
        ):
            step = _extract_step(event)
            if step:
                task_manager.add_step(task_id, step)

            # Capture the last tool result from generate_report
            if "tools" in event:
                for msg in event["tools"]["messages"]:
                    if hasattr(msg, "name") and msg.name == "generate_report":
                        try:
                            result = json.loads(msg.content)
                        except (json.JSONDecodeError, TypeError):
                            result = {"raw_output": msg.content}
    finally:
        await client.__aexit__(None, None, None)
        if settings.sandbox_enabled:
            await sandbox_manager.destroy(task_id)
            logger.info(f"Cleaned up sandbox for task {task_id}")

    return result or {"summary": "Task completed (no structured report generated)."}


def _extract_step(event: dict) -> dict[str, Any] | None:
    """Extract a human-readable step from a LangGraph stream event."""
    if "agent" in event:
        for msg in event["agent"]["messages"]:
            content = msg.content if isinstance(msg.content, str) else ""
            if content:
                return {"type": "agent_message", "content": content}
            # Handle tool_use blocks in content list
            if isinstance(msg.content, list):
                for block in msg.content:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        return {
                            "type": "tool_call",
                            "tool": block["name"],
                            "input": block.get("input", {}),
                        }
    if "tools" in event:
        for msg in event["tools"]["messages"]:
            return {
                "type": "tool_result",
                "tool": getattr(msg, "name", "unknown"),
                "content": msg.content[:500] if isinstance(msg.content, str) else str(msg.content)[:500],
            }
    return None
