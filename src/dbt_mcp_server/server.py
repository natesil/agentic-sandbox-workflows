"""Lightweight MCP server exposing dbt CLI commands."""

import os
import subprocess

from mcp.server.fastmcp import FastMCP

server = FastMCP("dbt", host=os.environ.get("MCP_HOST", "0.0.0.0"))

DBT_PROJECT_DIR = os.environ.get("DBT_PROJECT_DIR", "/app/dbt_project")
DBT_PATH = os.environ.get("DBT_PATH", "dbt")
DBT_CLI_TIMEOUT = int(os.environ.get("DBT_CLI_TIMEOUT", "120"))


def _run_dbt(args: list[str], timeout: int | None = None) -> str:
    """Shell out to dbt and return combined stdout+stderr."""
    cmd = [DBT_PATH] + args + ["--no-use-colors"]
    timeout = timeout or DBT_CLI_TIMEOUT
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=DBT_PROJECT_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        stdout, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        return f"dbt command timed out after {timeout}s"

    if proc.returncode != 0:
        return f"dbt exited with code {proc.returncode}:\n{stdout}"
    return stdout


@server.tool(name="build")
def build(select: str = "", vars: str = "") -> str:
    """Run dbt build (compile + run + test). Optionally select specific models."""
    args = ["build", "--quiet"]
    if select:
        args += ["--select", select]
    if vars:
        args += ["--vars", vars]
    return _run_dbt(args)


@server.tool(name="test")
def test(select: str = "", vars: str = "") -> str:
    """Run dbt test. Optionally select specific models/tests."""
    args = ["test", "--quiet"]
    if select:
        args += ["--select", select]
    if vars:
        args += ["--vars", vars]
    return _run_dbt(args)


@server.tool(name="compile")
def compile(select: str = "", vars: str = "") -> str:
    """Run dbt compile to check SQL syntax without executing."""
    args = ["compile", "--quiet"]
    if select:
        args += ["--select", select]
    if vars:
        args += ["--vars", vars]
    return _run_dbt(args)


@server.tool(name="run")
def run(select: str = "", vars: str = "") -> str:
    """Run dbt run to materialize models. Optionally select specific models."""
    args = ["run", "--quiet"]
    if select:
        args += ["--select", select]
    if vars:
        args += ["--vars", vars]
    return _run_dbt(args)


@server.tool(name="docs")
def docs() -> str:
    """Generate dbt documentation."""
    return _run_dbt(["docs", "generate"])
