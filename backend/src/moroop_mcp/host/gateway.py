from __future__ import annotations

from typing import Any

from mcp import Client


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

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        result = await self.client.call_tool(name, arguments)
        return to_json(result)
