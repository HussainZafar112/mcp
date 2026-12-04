from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from moroop_mcp.config import MCP_ALLOWED_HOSTS, database_dsn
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
        "MoRoOp contains records for the shifts returned by list_shifts; the dataset has nine observed shift IDs, including gaps. "
        "Use list_shifts before choosing an exact shift ID. Its time bounds are observed record timestamps, not scheduled boundaries. "
        "Job records link to operations by shift_id and job_id; dispatch events link to operations by shift_id and operation_id. "
        "Job payloads store kit_id and job_type; a kit_id is only a reference and does not prove consumption or identify a variant. "
        "Operation payloads store named goals, but no authoritative goal-to-position mapping or robot_id exists in telemetry. "
        "Timestamps are returned in UTC. Job/operation state, outcome, and termination_reason are separate source fields; do not derive one from another. "
        "Battery sensor fields tl/tr/bl/br identify top/bottom and left/right only; front/rear is undocumented. "
        "Kit stock is keyed by kit_id, color, and size and has no as-of timestamp. "
        "Use compare_shifts for shift-level comparisons. open_investigation and update_investigation are deliberate project-tracking write actions that ask the MCP client for approval and fail closed when approval is unavailable. They never command a robot. search_investigations returns linked evidence and the full status event history. A lack of matching records only supports a negative answer "
        "within the dataset's recorded time window."
    ),
    lifespan=server_lifespan,
)

# Importing registers the model-facing tools after the MCPServer object exists.
from moroop_mcp.mcp_server import tools as _registered_tools  # noqa: E402,F401

_asgi_app = mcp.streamable_http_app(
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=list(MCP_ALLOWED_HOSTS),
        # Native MCP clients usually omit Origin; if one sends it, accept only
        # the matching origin for a configured allowed host.
        allowed_origins=[f"http://{host}" for host in MCP_ALLOWED_HOSTS],
    )
)
app = ProtocolWireLog(_asgi_app)
