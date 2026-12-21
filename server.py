"""Kaggle MCP server: lets Claude search, read, download and submit on Kaggle.

Each tool lives in its own file in kaggle_tools/; this file only registers them.

Auth uses the official `kaggle` package, so credentials come from
~/.kaggle/access_token, the KAGGLE_API_TOKEN env var, `python -m kaggle auth login`,
or a legacy ~/.kaggle/kaggle.json.

Downloads go to KAGGLE_MCP_DATA_DIR (default: ~/kaggle-data).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:  # mcp SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from kaggle_tools import TOOLS

mcp = _Server("kaggle")
for tool in TOOLS:
    mcp.tool()(tool)


if __name__ == "__main__":
    mcp.run()
