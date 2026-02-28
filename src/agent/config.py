"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Agent service settings."""

    model_config = {"env_prefix": "WHISTLER_"}

    # API
    host: str = "0.0.0.0"
    port: int = 8000

    # LLM
    anthropic_api_key: str = ""
    llm_model: str = "claude-sonnet-4-6"

    # MCP connection (dbt-mcp server)
    mcp_url: str = "http://localhost:8080/mcp"

    # dbt project
    dbt_project_dir: str = str(
        Path(__file__).resolve().parent.parent / "dbt_project"
    )

    # Sandbox
    sandbox_enabled: bool = False
    sandbox_image: str = "whistler-sandbox:latest"
    sandbox_container_port: int = 8000
    sandbox_network: str = ""

    @property
    def project_path(self) -> Path:
        return Path(self.dbt_project_dir).resolve()


settings = Settings()
