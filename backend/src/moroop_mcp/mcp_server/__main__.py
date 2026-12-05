"""Run the MoRoOp MCP server over stdio so a desktop MCP client can launch it.

    python -m moroop_mcp.mcp_server

The client starts this process and exchanges JSON-RPC messages over stdin and
stdout, so nothing else may write to stdout. The tools, validation, approval
prompts and database are the same as the Streamable HTTP server the web host
starts; only the transport differs. Database settings come from the repository
.env, wherever the client launches the process from.
"""
from __future__ import annotations

from moroop_mcp.mcp_server.server import mcp


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
