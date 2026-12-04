"""Start the MCP server and exercise it with a separate official SDK client."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import socket
import subprocess
import sys
from pathlib import Path
from contextlib import AsyncExitStack

from mcp import Client


ROOT = Path(__file__).resolve().parents[1]


def available_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


async def verify(port: int | None = None, endpoint: str | None = None) -> dict:
    url = endpoint or f"http://127.0.0.1:{port}/mcp"
    process = None
    server_log = None
    if endpoint is None:
        assert port is not None
        env = os.environ.copy()
        env["MOROOP_MCP_HOST"] = "127.0.0.1"
        env["MOROOP_MCP_PORT"] = str(port)
        env["MOROOP_MCP_ALLOWED_HOSTS"] = f"127.0.0.1:{port},localhost:{port}"
        log_path = ROOT / "var" / "mcp-proof-server.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        server_log = log_path.open("a", encoding="utf-8")
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "moroop_mcp.mcp_server.server:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=ROOT, env=env, stdout=server_log, stderr=subprocess.STDOUT,
        )
    stack = AsyncExitStack()
    try:
        last_error: Exception | None = None
        for _ in range(100):
            if process is not None and process.poll() is not None:
                raise RuntimeError("MCP server exited before client connection")
            stack = AsyncExitStack()
            client = Client(url)
            try:
                await stack.enter_async_context(client)
                tools = await client.list_tools()
                break
            except Exception as exc:
                last_error = exc
                await stack.aclose()
                await asyncio.sleep(0.2)
        else:
            raise RuntimeError(f"Could not connect to MCP server: {last_error}")

        shifts = await client.call_tool("list_shifts", {})
        summary = await client.call_tool("get_shift_summary", {"shift_id": "2026_07_27_evening"})
        linked_evidence = await client.call_tool("get_job_evidence", {
            "shift_id": "2026_07_27_evening", "job_id": "1f686cec-b37a-4ce0-b833-bfa9bf558291",
        })
        inventory = await client.call_tool("search_kits", {"limit": 1, "offset": 0})
        inventory_payload = inventory.model_dump(mode="json", by_alias=True, exclude_none=True)
        inventory_data = inventory_payload.get("structuredContent", {})
        kit_id = (inventory_data.get("items") or [{}])[0].get("kit_id")
        kit_usage = await client.call_tool("get_kit_job_references", {"kit_id": kit_id}) if kit_id else None
        comparison = await client.call_tool("compare_shifts", {
            "shift_ids": ["2026_07_27_evening", "2026_07_27_morning"],
        })
        investigation_search = await client.call_tool("search_investigations", {"limit": 1, "offset": 0})
        investigations_before = investigation_search.model_dump(mode="json", by_alias=True, exclude_none=True).get("structuredContent", {}).get("page", {}).get("total", 0)
        invalid_filter = await client.call_tool("search_robot_states", {"charge_below": 42})
        # The MCP client intentionally has no elicitation callback. Use a valid
        # source reference so refusal proves approval is required.
        write_refusal = await client.call_tool("open_investigation", {
            "title": "MCP client approval proof",
            "summary": "A non-mutating proof that write elicitation fails closed.",
            "priority": "low",
            "evidence": [{
                "shift_id": "2026_07_27_evening", "entity_type": "job",
                "entity_id": "1f686cec-b37a-4ce0-b833-bfa9bf558291",
            }],
        })
        investigations_after_result = await client.call_tool("search_investigations", {"limit": 1, "offset": 0})
        investigations_after = investigations_after_result.model_dump(mode="json", by_alias=True, exclude_none=True).get("structuredContent", {}).get("page", {}).get("total", 0)
        return {
            "client": "Official MCP Python SDK Client",
            "transport": "Streamable HTTP",
            "endpoint": url,
            "discovered_tools": [tool.name for tool in tools.tools],
            "shift_discovery_result": shifts.model_dump(mode="json", by_alias=True, exclude_none=True),
            "call": "get_shift_summary(shift_id='2026_07_27_evening')",
            "result": summary.model_dump(mode="json", by_alias=True, exclude_none=True),
            "linked_job_evidence_result": linked_evidence.model_dump(mode="json", by_alias=True, exclude_none=True),
            "kit_search_result": inventory_payload,
            "kit_usage_result": kit_usage.model_dump(mode="json", by_alias=True, exclude_none=True) if kit_usage else None,
            "shift_comparison_result": comparison.model_dump(mode="json", by_alias=True, exclude_none=True),
            "investigation_search_result": investigation_search.model_dump(mode="json", by_alias=True, exclude_none=True),
            "invalid_filter_was_refused": bool(invalid_filter.is_error),
            "write_without_client_approval_was_refused": bool(write_refusal.is_error),
            "refused_write_left_investigation_count_unchanged": investigations_after == investigations_before,
        }
    finally:
        await stack.aclose()
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if server_log is not None:
            server_log.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--url", help="Connect to an already running MCP endpoint instead of starting a server")
    args = parser.parse_args()
    result = asyncio.run(verify(endpoint=args.url) if args.url else verify(available_port()))
    transcript = "# Independent MCP client proof\n\n```json\n" + json.dumps(result, indent=2, default=str) + "\n```\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(transcript, encoding="utf-8")
    print(transcript)


if __name__ == "__main__":
    main()
