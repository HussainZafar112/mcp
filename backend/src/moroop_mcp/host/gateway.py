from __future__ import annotations

from contextvars import ContextVar
from typing import Any

from mcp import Client
from mcp.types import ElicitResult


_host_approval: ContextVar[dict[str, str] | None] = ContextVar("mcp_host_approval", default=None)


async def _host_elicitation(context: Any, params: Any) -> ElicitResult:
    """Translate an explicit React confirmation into the SDK's elicitation reply.

    Other MCP clients handle elicitation themselves. The web host only accepts a
    grant containing the exact approval details supplied for the active call.
    """
    grant = _host_approval.get()
    message = params.message
    if grant and grant.get("details") and grant["details"] in message:
        return ElicitResult(action="accept", content={"approved": True})
    return ElicitResult(action="decline")


def to_json(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", by_alias=True, exclude_none=True)
    if isinstance(value, list):
        return [to_json(item) for item in value]
    if isinstance(value, dict):
        return {key: to_json(item) for key, item in value.items()}
    return value


class MCPGateway:
    def __init__(self, client: Client, initial_tools: list[Any] | None = None) -> None:
        self.client = client
        self._tool_cache = [to_json(tool) for tool in initial_tools] if initial_tools is not None else None

    async def list_tools(self) -> list[dict[str, Any]]:
        if self._tool_cache is not None:
            return self._tool_cache
        result = await self.client.list_tools()
        self._tool_cache = [to_json(tool) for tool in result.tools]
        return self._tool_cache

    async def call_tool(
        self, name: str, arguments: dict[str, Any], *, approval_grant: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        token = _host_approval.set(approval_grant)
        try:
            result = await self.client.call_tool(name, arguments)
            return to_json(result)
        finally:
            _host_approval.reset(token)


def create_mcp_client(url: str) -> Client:
    return Client(url, elicitation_callback=_host_elicitation)
