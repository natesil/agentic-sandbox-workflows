#!/bin/bash
set -e

echo "Starting dbt MCP server..."
echo "  Transport: ${MCP_TRANSPORT}"
echo "  Project dir: ${DBT_PROJECT_DIR}"

exec python -m dbt_mcp_server
