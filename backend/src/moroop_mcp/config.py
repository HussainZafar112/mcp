from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from psycopg2.extensions import make_dsn, parse_dsn


ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")


def database_dsn() -> str:
    configured = os.getenv("DATABASE_URL")
    if configured:
        parameters = parse_dsn(configured)
        options = parameters.get("options", "").strip()
        parameters["options"] = f"{options} -c timezone=UTC".strip()
        return make_dsn(**parameters)
    return make_dsn(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "moroop_db"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
        connect_timeout=5,
        application_name="northgate-moroop-mcp",
        options="-c timezone=UTC",
    )


MCP_HOST = os.getenv("MOROOP_MCP_HOST", "127.0.0.1")
MCP_PORT = int(os.getenv("MOROOP_MCP_PORT", "8001"))
MCP_ALLOWED_HOSTS = tuple(
    host.strip()
    for host in os.getenv(
        "MOROOP_MCP_ALLOWED_HOSTS",
        f"127.0.0.1:{MCP_PORT},localhost:{MCP_PORT},[::1]:{MCP_PORT}",
    ).split(",")
    if host.strip()
)
INVESTIGATION_ACTOR = os.getenv(
    "MOROOP_INVESTIGATION_ACTOR",
    os.getenv("MOROOP_ANNOTATION_ACTOR", "northgate-mcp"),
).strip() or "northgate-mcp"
# Set MOROOP_ALLOW_WRITES=false on a public deployment: the web host then
# refuses open_investigation/update_investigation, because its approval comes
# from the browser and the public host has no login.
ALLOW_WRITES = os.getenv("MOROOP_ALLOW_WRITES", "true").strip().lower() not in {"0", "false", "no", "off"}
# Whether the host saves history rows and protocol messages in PostgreSQL. The
# evaluation script turns this off so test calls never mix with real activity.
RECORD_HOST_ACTIVITY = os.getenv("MOROOP_RECORD_HOST_ACTIVITY", "true").strip().lower() not in {"0", "false", "no", "off"}
HOST_PORT = int(os.getenv("MOROOP_HOST_PORT", "8000"))
MCP_URL = os.getenv("MOROOP_MCP_URL", f"http://{MCP_HOST}:{MCP_PORT}/mcp")
AI_PROVIDER = os.getenv("AI_PROVIDER", "openrouter").strip().lower()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free")
OPENROUTER_REASONING_ENABLED = os.getenv("OPENROUTER_REASONING_ENABLED", "true").strip().lower() not in {"0", "false", "no"}
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
AI_API_KEY = (
    OPENROUTER_API_KEY if AI_PROVIDER == "openrouter"
    else OPENAI_API_KEY if AI_PROVIDER == "openai"
    else GROQ_API_KEY if AI_PROVIDER == "groq"
    else ""
)
AI_MODEL = (
    OPENROUTER_MODEL if AI_PROVIDER == "openrouter"
    else OPENAI_MODEL if AI_PROVIDER == "openai"
    else GROQ_MODEL if AI_PROVIDER == "groq"
    else ""
)
AI_CONFIGURED = (
    bool(AI_API_KEY) if AI_PROVIDER in {"openrouter", "openai", "groq"}
    else False
)
AI_BASE_URL = (
    "https://openrouter.ai/api/v1" if AI_PROVIDER == "openrouter"
    else "https://api.groq.com/openai/v1" if AI_PROVIDER == "groq"
    else None
)
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
