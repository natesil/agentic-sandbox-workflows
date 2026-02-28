"""Docker sandbox manager for isolated dbt execution environments."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

try:
    import docker
    from docker.errors import NotFound
except ImportError:
    docker = None  # type: ignore[assignment]
    NotFound = Exception  # type: ignore[assignment,misc]

if TYPE_CHECKING:
    import docker as _docker_types

import httpx

from agent.config import settings

logger = logging.getLogger(__name__)

HEALTH_TIMEOUT = 30  # seconds to wait for MCP server inside container
HEALTH_INTERVAL = 1  # seconds between health checks


@dataclass
class SandboxInfo:
    container_id: str
    container_name: str
    host_port: int
    mcp_url: str


class SandboxManager:
    """Manages Docker container lifecycle for sandboxed dbt-mcp execution."""

    def __init__(self):
        self._client: _docker_types.DockerClient | None = None
        self._sandboxes: dict[str, SandboxInfo] = {}

    @property
    def client(self) -> _docker_types.DockerClient:
        if docker is None:
            raise RuntimeError(
                "Docker SDK not installed. Run: pip install docker"
            )
        if self._client is None:
            self._client = docker.from_env()
        return self._client

    async def create(self, task_id: str) -> SandboxInfo:
        """Create a new sandbox container for a task.

        Starts the container, waits for the MCP server to become healthy,
        then returns connection info.
        """
        container_name = f"dbt-sandbox-{task_id}"
        use_network = bool(settings.sandbox_network)

        run_kwargs: dict = {
            "image": settings.sandbox_image,
            "name": container_name,
            "detach": True,
            "environment": {
                "MCP_TRANSPORT": "streamable-http",
                "DBT_PROJECT_DIR": "/app/dbt_project",
                "DBT_PROFILES_DIR": "/app/dbt_project",
            },
            "remove": False,
        }

        if use_network:
            run_kwargs["network"] = settings.sandbox_network
        else:
            run_kwargs["ports"] = {f"{settings.sandbox_container_port}/tcp": None}

        container = self.client.containers.run(**run_kwargs)

        if use_network:
            # Route via Docker network — use container name + internal port
            port = settings.sandbox_container_port
            mcp_url = f"http://{container_name}:{port}/mcp"
            host_port = 0
        else:
            # Route via host port mapping
            container.reload()
            port_bindings = container.ports.get(
                f"{settings.sandbox_container_port}/tcp"
            )
            if not port_bindings:
                raise RuntimeError(
                    f"No port binding found for container {container_name}"
                )
            host_port = int(port_bindings[0]["HostPort"])
            mcp_url = f"http://localhost:{host_port}/mcp"

        sandbox = SandboxInfo(
            container_id=container.id,
            container_name=container_name,
            host_port=host_port,
            mcp_url=mcp_url,
        )
        self._sandboxes[task_id] = sandbox
        logger.info(f"Created sandbox {container_name} -> {mcp_url}")

        # Wait for MCP server to be ready
        await self._wait_healthy(sandbox)

        return sandbox

    async def _wait_healthy(self, sandbox: SandboxInfo) -> None:
        """Poll the MCP server until it responds or timeout."""
        url = sandbox.mcp_url
        elapsed = 0.0
        async with httpx.AsyncClient() as client:
            while elapsed < HEALTH_TIMEOUT:
                try:
                    resp = await client.get(url, timeout=2)
                    if resp.status_code < 500:
                        logger.info(f"Sandbox {sandbox.container_name} healthy")
                        return
                except (httpx.ConnectError, httpx.ReadError, httpx.TimeoutException):
                    pass
                await asyncio.sleep(HEALTH_INTERVAL)
                elapsed += HEALTH_INTERVAL

        raise TimeoutError(
            f"Sandbox {sandbox.container_name} MCP server not ready after {HEALTH_TIMEOUT}s"
        )

    async def destroy(self, task_id: str) -> None:
        """Stop and remove the sandbox container for a task."""
        sandbox = self._sandboxes.pop(task_id, None)
        if sandbox is None:
            return

        try:
            container = self.client.containers.get(sandbox.container_id)
            container.stop(timeout=10)
            container.remove()
            logger.info(f"Destroyed sandbox {sandbox.container_name}")
        except NotFound:
            logger.warning(f"Container {sandbox.container_name} already removed")

    def get(self, task_id: str) -> SandboxInfo | None:
        return self._sandboxes.get(task_id)


# Module-level singleton
sandbox_manager = SandboxManager()


async def get_mcp_url(task_id: str) -> str:
    """Get the MCP URL for a task — sandbox URL if enabled, else default."""
    if not settings.sandbox_enabled:
        return settings.mcp_url

    sandbox = sandbox_manager.get(task_id)
    if sandbox is None:
        sandbox = await sandbox_manager.create(task_id)
    return sandbox.mcp_url
