from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from psycopg2.extensions import make_dsn


ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")


def database_dsn() -> str:
    configured = os.getenv("DATABASE_URL")
    if configured:
        return configured
    return make_dsn(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "moroop_db"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
        connect_timeout=5,
        application_name="northgate-moroop-mcp",
    )


MCP_HOST = os.getenv("MOROOP_MCP_HOST", "127.0.0.1")
MCP_PORT = int(os.getenv("MOROOP_MCP_PORT", "8001"))
HOST_PORT = int(os.getenv("MOROOP_HOST_PORT", "8000"))
MCP_URL = os.getenv("MOROOP_MCP_URL", f"http://{MCP_HOST}:{MCP_PORT}/mcp")
PROTOCOL_LOG_PATH = Path(os.getenv("MOROOP_PROTOCOL_LOG", ROOT_DIR / "var" / "protocol.jsonl"))
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
