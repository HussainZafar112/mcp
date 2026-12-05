"""Run the evaluation questions through the FastAPI host.

Default mode calls each case's tool directly through the host's MCP client and
checks the structured result. It needs no AI model and is deterministic.

--ai mode sends each question's text to /api/ask, so the configured model has to
choose tools itself. It checks that the expected tool (or a listed alternative whose result also
contains the answer) was called and that the
expected value appears in the free-text answer. Model output varies between
runs, so this mode reports a score and every miss rather than gating CI.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evaluations" / "cases.json"


def available_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def request_json(url: str, payload: dict[str, Any] | None = None, timeout: float = 10) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def lookup(value: Any, path: list[str | int]) -> Any:
    current = value
    for part in path:
        current = current[part]
    return current


def _utc(value: Any) -> datetime:
    text = str(value)
    parsed = datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)
    if parsed.utcoffset() is None:
        raise ValueError("datetime comparisons require timezone-aware values")
    return parsed.astimezone(timezone.utc)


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
        return _utc(actual) == _utc(expected)
    if comparison.startswith("sum:"):  # e.g. "sum:job_count" adds that field over a list
        key = comparison.split(":", 1)[1]
        return sum(item[key] for item in actual) == expected
    raise ValueError(f"Unsupported evaluation comparison: {comparison}")


def answer_patterns(case: dict[str, Any]) -> list[str]:
    """Regexes that must all match the model's answer for the case to pass."""
    if case.get("ai_answer_all"):
        return list(case["ai_answer_all"])
    expected, comparison = case["expected"], case.get("comparison", "equals")
    if comparison == "datetime":
        moment = _utc(expected)
        # Accept 06:29:04 or 6:29:04; fractional seconds and date wording vary.
        return [rf"(?<!\d)0?{moment.hour}:{moment.minute:02d}:{moment.second:02d}"]
    if isinstance(expected, bool) or comparison != "equals":
        raise ValueError(f"Case needs ai_answer_all: {case['question']}")
    if expected == 0 and not isinstance(expected, bool):
        return [r"\b(?:0|zero|no|none)\b"]  # "no operations failed" is a correct zero
    if isinstance(expected, int):
        return [rf"(?<![\d.]){expected}(?![\d])"]
    return [re.escape(str(expected)).replace("_", "[_ ]")]


def normalise_answer(text: str) -> str:
    text = text.replace("**", "").replace("`", "")
    return re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)  # 2,145 -> 2145


def check_ai_answer(case: dict[str, Any], answer: str, tools_called: list[str]) -> tuple[bool, bool, list[str]]:
    text = normalise_answer(answer)
    missing = [p for p in answer_patterns(case) if not re.search(p, text, re.IGNORECASE)]
    acceptable = {case["tool_name"], *case.get("ai_tools_any", [])}
    return bool(acceptable & set(tools_called)), not missing, missing


@contextmanager
def isolated_host() -> Iterator[str]:
    # Always run an isolated host/MCP pair. Reusing a process already on the
    # default ports can silently test stale tool registrations after edits.
    port = available_port()
    mcp_port = available_port()
    while mcp_port == port:
        mcp_port = available_port()
    base_url = f"http://127.0.0.1:{port}"
    host_log = ROOT / "var" / "evaluation-host.log"
    host_log.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "backend" / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["MOROOP_HOST_PORT"] = str(port)
    env["MOROOP_MCP_HOST"] = "127.0.0.1"
    env["MOROOP_MCP_PORT"] = str(mcp_port)
    env["MOROOP_MCP_URL"] = f"http://127.0.0.1:{mcp_port}/mcp"
    env["MOROOP_MCP_ALLOWED_HOSTS"] = f"127.0.0.1:{mcp_port},localhost:{mcp_port}"
    # Test calls must not appear in the History page or the protocol log.
    env["MOROOP_RECORD_HOST_ACTIVITY"] = "false"
    log_file = host_log.open("a", encoding="utf-8")
    host = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "moroop_mcp.host.app:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT, env=env, stdout=log_file, stderr=log_file,
    )
    try:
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
        if not ready:
            raise RuntimeError(f"Isolated FastAPI/MCP host did not become ready; inspect ignored log {host_log}")
        yield base_url
    finally:
        host.terminate()
        try:
            host.wait(timeout=10)
        except subprocess.TimeoutExpired:
            host.kill()
            host.wait()
        log_file.close()


def run_tool_cases(base_url: str, cases: list[dict[str, Any]]) -> int:
    passed = 0
    for case in cases:
        if case.get("expect_refusal"):
            passed += run_refusal_case(base_url, case)
            continue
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
    print(f"\nHost evaluation (tools, no AI): {passed}/{len(cases)} passed")
    return passed


def run_refusal_case(base_url: str, case: dict[str, Any]) -> int:
    """A bad request must be refused, by the host (HTTP 4xx) or by the MCP server (isError)."""
    try:
        response = request_json(f"{base_url}/api/call", {"tool_name": case["tool_name"], "arguments": case["arguments"]})
        result = response.get("result") or {}
        refused = bool(result.get("isError"))
        detail = " ".join(part.get("text", "") for part in result.get("content", []))
    except urllib.error.HTTPError as exc:
        refused = 400 <= exc.code < 500
        detail = f"HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')}"
    expected_text = case.get("refusal_contains")
    success = refused and (not expected_text or expected_text.lower() in detail.lower())
    print(f"{'PASS' if success else 'FAIL'} | refused: {case['question']} | {' '.join(detail.split())[:140]}")
    return int(success)


def ask_with_retry(base_url: str, question: str, retries: int = 2) -> dict[str, Any]:
    for attempt in range(retries + 1):
        try:
            return request_json(f"{base_url}/api/ask", {"question": question}, timeout=240)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code in {413, 429, 502} and attempt < retries:
                print(f"     provider returned {exc.code}; waiting 30s before retrying", flush=True)
                time.sleep(30)
                continue
            raise RuntimeError(f"HTTP {exc.code}: {detail[:700]}") from exc
    raise AssertionError("unreachable")


def run_ai_cases(base_url: str, cases: list[dict[str, Any]], delay: float) -> int:
    status = request_json(f"{base_url}/api/ai/status")
    if not status.get("configured"):
        raise SystemExit(f"AI provider '{status.get('provider')}' is not configured; set its key in .env first.")
    model = f"{status['provider']} / {status['model']}"
    print(f"AI evaluation with {model}: each question goes through /api/ask\n")
    rows: list[dict[str, Any]] = []
    cases = [case for case in cases if not case.get("expect_refusal")]
    for index, case in enumerate(cases, 1):
        if index > 1:
            time.sleep(delay)  # stay inside free-tier rate limits
        started = time.perf_counter()
        try:
            response = ask_with_retry(base_url, case["question"])
            answer = response.get("answer") or ""
            tools_called = [call.get("name") for call in response.get("tool_calls") or []]
            tool_ok, answer_ok, missing = check_ai_answer(case, answer, tools_called)
            error = None
        except Exception as exc:
            answer, tools_called, tool_ok, answer_ok, missing, error = "", [], False, False, [], str(exc)
        seconds = round(time.perf_counter() - started, 1)
        success = tool_ok and answer_ok
        rows.append({"question": case["question"], "expected_tool": case["tool_name"], "tools_called": tools_called,
                     "tool_ok": tool_ok, "answer_ok": answer_ok, "missing_patterns": missing,
                     "answer": answer, "error": error, "seconds": seconds})
        print(f"{'PASS' if success else 'FAIL'} | {index:>2}. {case['question']}")
        print(f"     tool {'ok ' if tool_ok else 'MISS'} expected {' or '.join([case['tool_name'], *case.get('ai_tools_any', [])])}, called {tools_called or 'nothing'} | {seconds}s")
        if not success:
            reason = error or (f"answer missing {missing}" if missing else "")
            if reason:
                print(f"     {reason}")
            if answer:
                print(f"     answer: {' '.join(answer.split())[:300]}")
    tool_hits = sum(row["tool_ok"] for row in rows)
    answer_hits = sum(row["answer_ok"] for row in rows)
    passed = sum(row["tool_ok"] and row["answer_ok"] for row in rows)
    print(f"\nAI evaluation ({model}): {passed}/{len(cases)} passed "
          f"(right tool {tool_hits}/{len(cases)}, expected value in answer {answer_hits}/{len(cases)})")
    report = ROOT / "var" / f"ai-evaluation-{datetime.now():%Y%m%d-%H%M%S}.json"
    report.write_text(json.dumps({"model": model, "passed": passed, "total": len(cases), "cases": rows},
                                 indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Full answers saved to {report.relative_to(ROOT)}")
    return passed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ai", action="store_true", help="send question text to the configured AI model via /api/ask")
    parser.add_argument("--delay", type=float, default=4.0, help="seconds between AI questions (default 4)")
    parser.add_argument("--only", type=int, nargs="*", help="run only these 1-based case numbers")
    args = parser.parse_args()
    # Model answers can contain characters the Windows console code page lacks.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    if args.only:
        cases = [cases[number - 1] for number in args.only]
    with isolated_host() as base_url:
        if args.ai:
            run_ai_cases(base_url, cases, args.delay)
            return 0  # model output varies; the score is a report, not a gate
        passed = run_tool_cases(base_url, cases)
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
