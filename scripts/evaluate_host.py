"""Run deterministic query cases through the FastAPI host's MCP client."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import socket
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evaluations" / "cases.json"


def available_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def request_json(url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read())


def lookup(value: Any, path: list[str | int]) -> Any:
    current = value
    for part in path:
        current = current[part]
    return current


def matches(actual: Any, expected: Any, comparison: str = "equals") -> bool:
    if comparison == "equals":
        return actual == expected
    if comparison == "not_equals":
        return actual != expected
    if comparison == "gt":
        return actual > expected
    if comparison == "length_equals":
        return len(actual) == expected
    if comparison == "datetime":
        def utc(value: Any) -> datetime:
            text = str(value)
            parsed = datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)
            if parsed.utcoffset() is None:
                raise ValueError("datetime comparisons require timezone-aware values")
            return parsed.astimezone(timezone.utc)

        return utc(actual) == utc(expected)
    raise ValueError(f"Unsupported evaluation comparison: {comparison}")


def main() -> int:
    # Always run an isolated host/MCP pair. Reusing a process already on the
    # default ports can silently test stale tool registrations after edits.
    port = available_port()
    mcp_port = available_port()
    while mcp_port == port:
        mcp_port = available_port()
    base_url = f"http://127.0.0.1:{port}"
    host = None
    host_log = ROOT / "var" / "evaluation-host.log"
    host_log.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "backend" / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["MOROOP_HOST_PORT"] = str(port)
    env["MOROOP_MCP_HOST"] = "127.0.0.1"
    env["MOROOP_MCP_PORT"] = str(mcp_port)
    env["MOROOP_MCP_URL"] = f"http://127.0.0.1:{mcp_port}/mcp"
    env["MOROOP_MCP_ALLOWED_HOSTS"] = f"127.0.0.1:{mcp_port},localhost:{mcp_port}"
    log_file = host_log.open("a", encoding="utf-8")
    host = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "moroop_mcp.host.app:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT, env=env, stdout=log_file, stderr=log_file,
    )
    ready = False
    for _ in range(180):
        if host.poll() is not None:
            break
        try:
            request_json(f"{base_url}/api/health")
            ready = True
            break
        except Exception:
            time.sleep(0.5)
    log_file.close()
    if not ready:
        host.terminate()
        host.wait(timeout=10)
        raise RuntimeError(f"Isolated FastAPI/MCP host did not become ready; inspect ignored log {host_log}")

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    passed = 0
    try:
        for case in cases:
            try:
                response = request_json(f"{base_url}/api/call", {
                    "tool_name": case["tool_name"], "arguments": case["arguments"],
                })
                result = response["result"].get("structuredContent", {})
                assertions = case.get("assertions") or [{
                    "path": case["path"], "expected": case["expected"],
                    "comparison": case.get("comparison", "equals"),
                }]
                actual = [lookup(result, assertion["path"]) for assertion in assertions]
                success = all(
                    matches(value, assertion["expected"], assertion.get("comparison", "equals"))
                    for value, assertion in zip(actual, assertions)
                )
            except Exception as exc:
                actual = f"ERROR: {exc}"
                success = False
            label = f"QA {case['qa_id']} | " if case.get("qa_id") else ""
            if case.get("assertions"):
                expectation = f"{len(case['assertions'])} assertions"
                shown_actual = [
                    f"length={len(value)}" if assertion.get("comparison") == "length_equals" else value
                    for value, assertion in zip(actual, case["assertions"])
                ] if not isinstance(actual, str) else actual
            else:
                expectation = f"{case.get('comparison', 'equals')} {case['expected']}"
                shown_actual = actual
            print(f"{'PASS' if success else 'FAIL'} | {label}{case['question']} | {expectation} | actual={shown_actual}")
            passed += int(success)
    finally:
        if host is not None:
            host.terminate()
            try:
                host.wait(timeout=10)
            except subprocess.TimeoutExpired:
                host.kill()
                host.wait()
    print(f"\nHost evaluation: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
