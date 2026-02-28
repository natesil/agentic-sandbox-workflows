FROM python:3.12-slim-bookworm

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python packages
RUN pip install --no-cache-dir \
    "dbt-core>=1.9.0" \
    "dbt-duckdb>=1.9.0" \
    "mcp[cli]>=1.20"

# Copy entrypoint (before switching user)
COPY src/sandbox-image/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# Copy the lightweight MCP server
COPY src/dbt_mcp_server/ /app/src/dbt_mcp_server/

# Copy dbt project and data
COPY src/sandbox-image/dbt_project/ /app/dbt_project/

# Install dbt deps at build time
RUN cd /app/dbt_project && dbt deps --profiles-dir .

# Environment configuration
ENV MCP_TRANSPORT=streamable-http
ENV DBT_PROJECT_DIR=/app/dbt_project
ENV DBT_PROFILES_DIR=/app/dbt_project
ENV DBT_PATH=/usr/local/bin/dbt
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
