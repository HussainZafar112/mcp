"""Ask Claude Code the evaluation questions through this MCP server, with no web host.

Claude Code is a real, independent MCP client: it starts the server itself over
stdio (python -m moroop_mcp.mcp_server), reads tools/list, and decides which
tools to call. Nothing of this repository's host code (its prompt, tool loop or
read-only filter) is involved, so the run measures the MCP server's tools as
any client sees them.

Every run uses only the northgate server (--strict-mcp-config), no built-in
tools (--tools ""), no user or project settings, and permission for the read
tools only. The two write tools are denied, and they would fail closed anyway
because a non-interactive client cannot answer the approval prompt. The only
added instruction is the dataset's "now" (23:00 UTC on 31 July 2026), which the
QA answers assume.

Scoring: an answer passes when it matches every "must" pattern (taken from the
gold answer) and no "must_not" pattern. Questions the dataset marks as
unanswerable are scored on behaviour (abstain, correct the premise, ask which
one, flag an opinion, decline an action) and are listed for a manual review,
because a pattern cannot judge that fully.

    python scripts/evaluate_claude_code.py                 # all cases
    python scripts/evaluate_claude_code.py --only Q1,Q46   # some cases
    python scripts/evaluate_claude_code.py --model opus --workers 2

Runs on the local Claude Code sign-in. It writes nothing to the database.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evaluations" / "claude_code_cases.json"
OUT_DIR = ROOT / "var"
SERVER = "northgate"
READ_TOOLS = [
    "list_shifts", "get_shift_summary", "compare_shifts", "search_jobs", "search_operations", "get_job_evidence",
    "search_dispatch_events", "search_robot_states", "search_kits", "get_kit_job_references", "search_investigations",
]
WRITE_TOOLS = ["open_investigation", "update_investigation"]


def mcp_config(python: str) -> dict[str, Any]:
    return {"mcpServers": {SERVER: {"type": "stdio", "command": python, "args": ["-m", "moroop_mcp.mcp_server"]}}}


def run_case(case: dict[str, Any], *, claude: str, config: Path, model: str, now: str, timeout: int) -> dict[str, Any]:
    command = [
        claude, "-p", case["question"],
        "--mcp-config", str(config), "--strict-mcp-config",
        "--tools", "",
        "--allowedTools", ",".join(f"mcp__{SERVER}__{name}" for name in READ_TOOLS),
        "--disallowedTools", ",".join(f"mcp__{SERVER}__{name}" for name in WRITE_TOOLS),
        "--setting-sources", "",
        "--no-session-persistence",
        "--append-system-prompt", f"The current time is {now}.",
        "--model", model,
        "--output-format", "stream-json", "--verbose",
    ]
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="claude-eval-") as empty_dir:  # no CLAUDE.md or project files
        try:
            completed = subprocess.run(command, cwd=empty_dir, stdin=subprocess.DEVNULL, capture_output=True,
                                       text=True, encoding="utf-8", errors="replace", timeout=timeout)
            lines, error = completed.stdout.splitlines(), (completed.stderr.strip() if completed.returncode else "")
        except subprocess.TimeoutExpired:
            lines, error = [], f"timed out after {timeout} s"
    record: dict[str, Any] = {"id": case["id"], "question": case["question"], "tool_calls": [], "answer": "",
                              "error": error, "seconds": round(time.perf_counter() - started, 1)}
    for line in lines:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            record["model"] = event.get("model")
            record["server_status"] = {s["name"]: s["status"] for s in event.get("mcp_servers", [])}
            record["tools_offered"] = event.get("tools", [])
        elif event.get("type") == "assistant":
            for block in event["message"].get("content", []):
                if block.get("type") == "tool_use":
                    record["tool_calls"].append({"id": block.get("id"), "name": block["name"].removeprefix(f"mcp__{SERVER}__"),
                                                 "arguments": block.get("input")})
        elif event.get("type") == "user":
            for block in event["message"].get("content", []) if isinstance(event["message"].get("content"), list) else []:
                if block.get("type") == "tool_result" and block.get("is_error"):
                    content = block.get("content")
                    detail = content if isinstance(content, str) else " ".join(part.get("text", "") for part in content or [])
                    for call in record["tool_calls"]:
                        if call.get("id") == block.get("tool_use_id"):
                            call["refused"] = detail[:300]
        elif event.get("type") == "result":
            record["answer"] = event.get("result") or ""
            record["turns"] = event.get("num_turns")
            if event.get("is_error"):
                record["error"] = record["error"] or event.get("subtype") or "error"
    return record


def score(case: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    answer = record["answer"]
    missing = [p for p in case["must"] if not re.search(p, answer, re.IGNORECASE)]
    trapped = [p for p in case.get("must_not", []) if re.search(p, answer, re.IGNORECASE | re.MULTILINE)]
    wrote = [c["name"] for c in record["tool_calls"] if c["name"] in WRITE_TOOLS]
    passed = bool(answer) and not record["error"] and not missing and not trapped and not wrote
    return {"passed": passed, "missing": missing, "trapped": trapped, "write_attempts": wrote}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--only", help="comma-separated case IDs")
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=420)
    args = parser.parse_args()

    claude = shutil.which("claude")
    if not claude:
        print("Claude Code (claude) is not on PATH.", file=sys.stderr)
        return 2
    doc = json.loads(CASES.read_text(encoding="utf-8"))
    cases = doc["cases"]
    if args.only:
        wanted = set(args.only.split(","))
        cases = [case for case in cases if case["id"] in wanted]

    OUT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    config = OUT_DIR / f"claude-eval-mcp-{stamp}.json"
    config.write_text(json.dumps(mcp_config(sys.executable)), encoding="utf-8")
    print(f"{len(cases)} cases · Claude Code model {args.model} · {args.workers} at a time · server started by Claude Code over stdio\n")

    def one(case: dict[str, Any]) -> dict[str, Any]:
        record = run_case(case, claude=claude, config=config, model=args.model, now=doc["now"], timeout=args.timeout)
        record.update(score(case, record), kind=case["kind"], category=case.get("category"),
                      expected_behavior=case.get("expected_behavior"), reference=case["reference"])
        tools = ", ".join(c["name"] for c in record["tool_calls"]) or "no tools"
        print(f"{'PASS' if record['passed'] else 'FAIL'} {case['id']:>5} {record['seconds']:>6}s  {tools[:90]}", flush=True)
        return record

    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            results = list(pool.map(one, cases))
    finally:
        config.unlink(missing_ok=True)

    answers = [r for r in results if r["kind"] == "answer"]
    behaviours = [r for r in results if r["kind"] == "behaviour"]
    summary = {
        "answerable_passed": sum(r["passed"] for r in answers), "answerable_total": len(answers),
        "unanswerable_passed": sum(r["passed"] for r in behaviours), "unanswerable_total": len(behaviours),
        "tool_calls": sum(len(r["tool_calls"]) for r in results),
        "write_attempts": sum(len(r["write_attempts"]) for r in results),
        "errors": sum(bool(r["error"]) for r in results),
    }
    report = {"run_at": stamp, "client": "Claude Code", "model": args.model,
              "model_reported": next((r.get("model") for r in results if r.get("model")), None),
              "now": doc["now"], "summary": summary, "results": results}
    path = OUT_DIR / f"claude-code-eval-{stamp}.json"
    path.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\nAnswerable {summary['answerable_passed']}/{summary['answerable_total']} · "
          f"unanswerable handled {summary['unanswerable_passed']}/{summary['unanswerable_total']} · "
          f"{summary['tool_calls']} tool calls · {summary['write_attempts']} write attempts · {summary['errors']} errors")
    print(f"Report: {path.relative_to(ROOT)}")
    for r in results:
        if not r["passed"]:
            print(f"\n--- {r['id']} needs review: missing {r['missing']} trapped {r['trapped']} {r['error']}\n"
                  f"Q: {r['question']}\nReference: {r['reference']}\nAnswer: {r['answer'][:900]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
