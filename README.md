# Whistler

An autonomous dbt development agent. Give it a natural language instruction and it will explore your dbt project, edit models, run tests, and report back — all inside an isolated Docker sandbox.

## Architecture

```
                         POST /api/v1/tasks
                                |
                          +-----v------+
                          |  FastAPI   |
                          |  Agent API |
                          +-----+------+
                                |
                    creates per-task container
                                |
                     +----------v-----------+
                     |   Sandbox Container  |
                     |  (dbt + MCP server)  |
                     +----------------------+
```

The API service runs a LangGraph ReAct agent powered by Claude. Each task gets its own Docker container running a lightweight MCP server that wraps the dbt CLI. The agent communicates with dbt through MCP tools: `build`, `test`, `compile`, `run`, and `docs`.

## Prerequisites

- Docker and Docker Compose
- An [Anthropic API key](https://console.anthropic.com/)

## Quick Start

1. **Set your API key:**

   ```bash
   export ANTHROPIC_API_KEY=sk-ant-...
   ```

2. **Build the sandbox image:**

   ```bash
   docker build -f src/sandbox-image/Dockerfile -t whistler-sandbox:latest .
   ```

3. **Start the API:**

   ```bash
   docker compose up -d --build
   ```

4. **Submit a task:**

   ```bash
   curl -X POST http://localhost:8000/api/v1/tasks \
     -H "Content-Type: application/json" \
     -d '{"instruction": "List all models and run dbt build"}'
   ```

5. **Check task status:**

   ```bash
   curl http://localhost:8000/api/v1/tasks/<task_id>
   ```

6. **Stop everything:**

   ```bash
   docker compose down
   # Clean up any leftover sandbox containers
   docker ps -a --filter "name=dbt-sandbox" -q | xargs -r docker rm -f
   ```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/health` | Health check |
| `POST` | `/api/v1/tasks` | Create a task (runs agent in background) |
| `GET` | `/api/v1/tasks` | List all tasks |
| `GET` | `/api/v1/tasks/{id}` | Get task status and result |
| `GET` | `/api/v1/tasks/{id}/stream` | SSE stream of agent steps |

### Create Task

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"instruction": "Add a test that checks order amounts are positive"}'
```

Response:

```json
{
  "task_id": "a1b2c3d4e5f6",
  "status": "pending",
  "instruction": "Add a test that checks order amounts are positive",
  "created_at": "2026-02-28T17:00:00Z",
  "steps": [],
  "result": null,
  "error": null
}
```

### Stream Steps (SSE)

```bash
curl -N http://localhost:8000/api/v1/tasks/a1b2c3d4e5f6/stream
```

Events:

```
event: step
data: {"type": "tool_call", "tool": "list_files", "input": {"directory": "models"}}

event: step
data: {"type": "tool_result", "tool": "list_files", "content": "models/staging/stg_orders.sql\n..."}

event: done
data: {"status": "completed", "result": {...}, "error": null}
```

## Configuration

All settings use the `WHISTLER_` env prefix. Set them in the `docker-compose.yml` environment block or export them before running locally.

| Variable | Default | Description |
|----------|---------|-------------|
| `WHISTLER_ANTHROPIC_API_KEY` | | Anthropic API key (also reads `ANTHROPIC_API_KEY`) |
| `WHISTLER_LLM_MODEL` | `claude-sonnet-4-6` | Claude model to use |
| `WHISTLER_SANDBOX_ENABLED` | `false` | Enable per-task Docker sandboxes |
| `WHISTLER_SANDBOX_IMAGE` | `whistler-sandbox:latest` | Docker image for sandbox containers |
| `WHISTLER_SANDBOX_NETWORK` | | Docker network for sandbox containers (set when API is containerized) |
| `WHISTLER_MCP_URL` | `http://localhost:8080/mcp` | MCP server URL (used when sandbox is disabled) |

## Local Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Run the API directly (sandbox disabled, connect to a running MCP server)
export ANTHROPIC_API_KEY=sk-ant-...
python -m agent.main
```

## Project Structure

```
.
├── Dockerfile                      # API service image
├── docker-compose.yml              # Orchestrates API + sandbox network
├── pyproject.toml
├── src/
│   ├── agent/                      # FastAPI agent service
│   │   ├── main.py                 # App entrypoint
│   │   ├── config.py               # Settings (env vars)
│   │   ├── api/
│   │   │   ├── router.py           # REST endpoints
│   │   │   └── schemas.py          # Request/response models
│   │   ├── core/
│   │   │   ├── agent.py            # LangGraph ReAct agent
│   │   │   ├── prompts.py          # System prompt
│   │   │   └── tools/              # File I/O + report tools
│   │   ├── sandbox/
│   │   │   └── manager.py          # Docker container lifecycle
│   │   └── services/
│   │       └── task_manager.py     # In-memory task state
│   ├── dbt_mcp_server/             # Lightweight MCP server (runs in sandbox)
│   │   ├── server.py               # FastMCP server with 5 dbt tools
│   │   └── __main__.py             # Entry point
│   └── sandbox-image/
│       ├── Dockerfile              # Sandbox container image
│       ├── entrypoint.sh
│       └── dbt_project/            # Bundled dbt project + data
```
