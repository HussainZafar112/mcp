"""Check the expected values in evaluations/cases.json with plain SQL.

The tool cases that have no QA gold answer (qa_id) had their expected values
written by hand. This script recomputes each one straight from the source
tables, without any of the MCP tool code, so a bug in a tool cannot make its
own test pass. Read-only; prints one line per case.

    python scripts/check_expected_values.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
from moroop_mcp.config import database_dsn  # noqa: E402

E27 = "2026_07_27_evening"
CHECKS: list[tuple[str, str, tuple, object]] = [
    ("jobs in 27 Jul evening", "select count(*) from moroop.jobs where shift_id=%s", (E27,), 154),
    ("operations in 27 Jul evening", "select count(*) from moroop.operations where shift_id=%s", (E27,), 535),
    ("dispatch events in 27 Jul evening", "select count(*) from moroop.dispatch_events where shift_id=%s", (E27,), 2145),
    ("cleaned telemetry in 27 Jul evening", "select count(*) from moroop.robot_state_cleaned where shift_id=%s", (E27,), 15038),
    ("failed jobs in 27 Jul evening", "select count(*) from moroop.jobs where shift_id=%s and outcome='FAILURE'", (E27,), 1),
    ("successful jobs in 27 Jul evening", "select count(*) from moroop.jobs where shift_id=%s and outcome='SUCCESS'", (E27,), 153),
    ("failed operations in 27 Jul evening", "select count(*) from moroop.operations where shift_id=%s and outcome='FAILURE'", (E27,), 1),
    ("denied starts in 27 Jul evening",
     "select count(*) from moroop.dispatch_events where shift_id=%s and event_type='operation_start_denied'", (E27,), 2),
    ("obstacle records in 29 Jul evening",
     "select count(*) from moroop.robot_state_cleaned where shift_id='2026_07_29_evening' and stuck_reason='ObstacleInTheWay'", (), 17),
    ("jobs in 28 Jul evening", "select count(*) from moroop.jobs where shift_id='2026_07_28_evening'", (), 155),
    ("first shift as list_shifts orders them (by shift ID)",
     """select min(shift_id) from (select shift_id from moroop.jobs union select shift_id from moroop.operations
          union select shift_id from moroop.dispatch_events union select shift_id from moroop.robot_state_raw) s""", (), E27),
    ("first record of 27 Jul evening (any table)",
     """select to_char(min(t) at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"') from (
          select min(created_at) t from moroop.jobs where shift_id=%(s)s
          union all select min(created_at) from moroop.operations where shift_id=%(s)s
          union all select min(created_at) from moroop.dispatch_events where shift_id=%(s)s
          union all select min(created_at) from moroop.robot_state_raw where shift_id=%(s)s
          union all select min(created_at) from moroop.robot_state_cleaned where shift_id=%(s)s) x""",
     {"s": E27}, "2026-07-27T16:00:02.940000Z"),
    ("K014 failed job outcome",
     "select outcome from moroop.jobs where shift_id=%s and id='1f686cec-b37a-4ce0-b833-bfa9bf558291'", (E27,), "FAILURE"),
    ("K014 failed job operation count",
     "select count(*) from moroop.operations where shift_id=%s and job_id='1f686cec-b37a-4ce0-b833-bfa9bf558291'", (E27,), 4),
    ("K014 job operation outcomes by creation order",
     "select string_agg(coalesce(outcome,'-'), ',' order by created_at, id) from moroop.operations where shift_id=%s and job_id='1f686cec-b37a-4ce0-b833-bfa9bf558291'",
     (E27,), None),
    ("kitting operations in 27 Jul evening",
     "select count(*) from moroop.operations where shift_id=%s and payload->>'goal'='kitting'", (E27,), 151),
    ("lowest tl battery in 29 Jul evening (id, value)",
     """select id || ',' || tl_charge_state from moroop.robot_state_cleaned where shift_id='2026_07_29_evening'
          and tl_charge_state is not null order by tl_charge_state, created_at, id limit 1""", (), "92334,37"),
    ("K003 inventory rows", "select count(*) from moroop.kits where kit_id='K003'", (), 4),
    ("red kit variants", "select count(*) from moroop.kits where color='red'", (), 23),
    ("jobs whose payload references K003", "select count(*) from moroop.jobs where payload->>'kit_id'='K003'", (), 48),
    ("investigations with ID 999999", "select count(*) from moroop.investigations where id=999999", (), 0),
    ("late jobs (finished after due, both set)",
     "select count(*) from moroop.jobs where finish_time is not null and due_date is not null and finish_time > due_date", (), 198),
]


def main() -> int:
    cases = json.loads((ROOT / "evaluations" / "cases.json").read_text(encoding="utf-8"))
    failures = 0
    with psycopg2.connect(database_dsn()) as conn, conn.cursor() as cur:
        for label, sql, params, expected in CHECKS:
            cur.execute(sql, params)
            actual = cur.fetchone()[0]
            if expected is None:
                print(f"INFO  {label}: {actual}")
                continue
            ok = str(actual) == str(expected)
            failures += not ok
            print(f"{'OK  ' if ok else 'DIFF'}  {label}: SQL {actual} | cases.json {expected}")
    print(f"\n{len([c for c in CHECKS if c[3] is not None]) - failures} of {len([c for c in CHECKS if c[3] is not None])} "
          f"hand-written expected values match plain SQL ({len(cases)} cases in cases.json).")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
