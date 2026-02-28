"""Entry point: python -m dbt_mcp_server"""

import os

from dbt_mcp_server.server import server

transport = os.environ.get("MCP_TRANSPORT", "stdio")
server.run(transport=transport)
