"""File I/O tools for reading/writing dbt project files.

All paths are sandboxed to the dbt project directory to prevent traversal attacks.
"""

from pathlib import Path

from langchain_core.tools import tool

from agent.config import settings


def _resolve_safe(relative_path: str) -> Path:
    """Resolve a relative path safely within the project directory.

    Raises ValueError if the path escapes the project root.
    """
    project_root = settings.project_path
    resolved = (project_root / relative_path).resolve()
    if not str(resolved).startswith(str(project_root)):
        raise ValueError(f"Path '{relative_path}' escapes the project directory")
    return resolved


@tool
def read_file(path: str) -> str:
    """Read a file from the dbt project directory.

    Args:
        path: Relative path within the dbt project (e.g. 'models/staging/stg_orders.sql')

    Returns:
        The file contents as a string.
    """
    resolved = _resolve_safe(path)
    if not resolved.exists():
        return f"Error: File not found: {path}"
    return resolved.read_text()


@tool
def write_file(path: str, content: str) -> str:
    """Write or overwrite a file in the dbt project directory.

    Args:
        path: Relative path within the dbt project (e.g. 'models/staging/stg_orders.sql')
        content: The full file content to write.

    Returns:
        Confirmation message.
    """
    resolved = _resolve_safe(path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(content)
    return f"Successfully wrote {path} ({len(content)} bytes)"


@tool
def list_files(directory: str = ".") -> str:
    """List files in a directory of the dbt project.

    Args:
        directory: Relative directory path within the dbt project (default: project root).

    Returns:
        Newline-separated list of file paths relative to the project root.
    """
    resolved = _resolve_safe(directory)
    if not resolved.is_dir():
        return f"Error: Not a directory: {directory}"

    project_root = settings.project_path
    files = []
    for p in sorted(resolved.rglob("*")):
        if p.is_file() and ".dbt" not in str(p) and "target" not in str(p):
            files.append(str(p.relative_to(project_root)))
    return "\n".join(files) if files else "No files found."


file_tools = [read_file, write_file, list_files]
