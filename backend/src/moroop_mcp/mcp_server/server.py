from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from mcp.server import MCPServer
from moroop_mcp.config import database_dsn
from moroop_mcp.db.pool import PostgresDatabase
from moroop_mcp.protocol_log import ProtocolWireLog


@dataclass
class AppContext:
    database: PostgresDatabase


@asynccontextmanager
async def server_lifespan(server: MCPServer) -> AsyncIterator[AppContext]:
    database = PostgresDatabase(database_dsn())
    try:
        yield AppContext(database=database)
    finally:
        database.close()


mcp = MCPServer(
    "northgate-moroop",
    instructions=(
        "MoRoOp contains operational records from nine shifts. Use exact shift IDs and paged searches. "
        "Job records link to operations by shift_id and job_id; dispatch events link to operations by shift_id and operation_id. "
        "Job payloads store kit_id and job_type. Operation payloads store named goals. Robot observations store position IDs. "
        "A lack of matching records only supports a negative answer within the dataset's recorded time window."
    ),
    lifespan=server_lifespan,
)

# Importing registers the model-facing tools after the MCPServer object exists.
from moroop_mcp.mcp_server import tools as _registered_tools  # noqa: E402,F401

_asgi_app = mcp.streamable_http_app()
app = ProtocolWireLog(_asgi_app)
