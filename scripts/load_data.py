import argparse
import getpass
import json
import os
from pathlib import Path

import pyarrow.parquet as pq
import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import Json, execute_values


REPO_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(REPO_ROOT / ".env")


JSON_COLUMNS = {
    "jobs": {"payload", "operations"},
    "operations": {"payload", "dependencies"},
    "dispatch_events": {"changes", "meta_data"},
    "robot_state_raw": {"diagnostics"},
    "robot_state_cleaned": {"diagnostics"},
    "qa": {"difficulty_components", "gold_answer"},
}

TABLE_COLUMNS = {
    "jobs": (
        "id", "created_at", "payload", "operations", "state", "outcome",
        "termination_reason", "release_date", "start_time", "due_date",
        "finish_time",
    ),
    "operations": (
        "id", "created_at", "payload", "priority", "job_id", "dependencies",
        "state", "outcome", "termination_reason", "retry_count", "start_time",
        "finish_time",
    ),
    "dispatch_events": (
        "id", "created_at", "event_type", "operation_id", "changes", "meta_data",
    ),
    "robot_state_raw": (
        "id", "created_at", "operating_mode", "state", "stuck_reason", "pos_x",
        "pos_y", "pos_theta", "velocity_x", "velocity_y", "velocity_omega",
        "current_position_id", "navigating_to_position_id",
        "last_navigated_position_id", "next_goal_timestamp", "tl_charge_state",
        "tr_charge_state", "bl_charge_state", "br_charge_state",
        "is_robot_charging", "tl_charging", "tr_charging", "bl_charging",
        "br_charging", "robot_uptime", "diagnostics",
    ),
    "robot_state_cleaned": (
        "id", "created_at", "operating_mode", "state", "stuck_reason", "pos_x",
        "pos_y", "pos_theta", "velocity_x", "velocity_y", "velocity_omega",
        "current_position_id", "navigating_to_position_id",
        "last_navigated_position_id", "next_goal_timestamp", "tl_charge_state",
        "tr_charge_state", "bl_charge_state", "br_charge_state",
        "is_robot_charging", "tl_charging", "tr_charging", "bl_charging",
        "br_charging", "robot_uptime", "diagnostics",
    ),
    "kits": ("kit_id", "color", "size", "quantity"),
    "qa": (
        "id", "question_variants", "answer_type", "answerable", "topic",
        "difficulty", "difficulty_components", "gold_answer", "nl_gold_answer",
        "flags", "notes", "unanswerable_category", "expected_behavior",
        "expected_response", "unanswerable_reason", "trap_answer",
    ),
}

PRIMARY_KEYS = {
    "jobs": ("shift_id", "id"),
    "operations": ("shift_id", "id"),
    "dispatch_events": ("shift_id", "id"),
    "robot_state_raw": ("shift_id", "id"),
    "robot_state_cleaned": ("shift_id", "id"),
    "kits": ("kit_id", "color", "size"),
    "qa": ("id",),
}


def jsonb_value(value):
    if value is None:
        return None
    if isinstance(value, str):
        value = json.loads(value)
    return Json(value)


def insert_rows(cursor, table, rows, shift_id=None):
    columns = TABLE_COLUMNS[table]
    insert_columns = (("shift_id",) + columns) if shift_id is not None else columns
    conflict_columns = PRIMARY_KEYS[table]
    values = []

    for row in rows:
        row_values = []
        if shift_id is not None:
            row_values.append(shift_id)
        for column in columns:
            value = row[column]
            if column in JSON_COLUMNS.get(table, set()):
                value = jsonb_value(value)
            row_values.append(value)
        values.append(tuple(row_values))

    if not values:
        return 0

    column_sql = ", ".join(insert_columns)
    conflict_sql = ", ".join(conflict_columns)
    query = (
        f"INSERT INTO moroop.{table} ({column_sql}) VALUES %s "
        f"ON CONFLICT ({conflict_sql}) DO NOTHING"
    )
    execute_values(cursor, query, values, page_size=1000)
    return cursor.rowcount


def load_parquet(cursor, path, table, shift_id=None):
    rows = pq.read_table(path).to_pylist()
    inserted = insert_rows(cursor, table, rows, shift_id)
    print(f"{table} ({shift_id or path.name}): inserted {inserted} rows")


def connect_to_database():
    dsn = os.environ.get("DATABASE_URL")
    if dsn:
        return psycopg2.connect(dsn)

    return psycopg2.connect(
        host=os.environ.get("PGHOST", "localhost"),
        port=os.environ.get("PGPORT", "5432"),
        dbname=os.environ.get("PGDATABASE", "moroop_db"),
        user=os.environ.get("PGUSER", "postgres"),
        password=getpass.getpass("PostgreSQL password: "),
    )


def main():
    parser = argparse.ArgumentParser(
        description="Load the local MoRoOp Parquet dataset into moroop_db."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data") / "moroop" / "data",
        help="Path to the downloaded MoRoOp data directory",
    )
    args = parser.parse_args()

    data_dir = args.data_dir
    if not data_dir.is_dir():
        raise SystemExit(f"Dataset directory does not exist: {data_dir}")

    with connect_to_database() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database()")
            database_name = cursor.fetchone()[0]
            if database_name != "moroop_db":
                raise SystemExit(
                    f"Connected to {database_name!r}, not 'moroop_db'. "
                    "Update your PostgreSQL connection settings to use the intended database."
                )
            cursor.execute("SELECT to_regclass('moroop.jobs')")
            if cursor.fetchone()[0] is None:
                raise SystemExit(
                    "Table moroop.jobs does not exist. Run database/schema.sql in the "
                    "moroop_db database first, then refresh pgAdmin."
                )

            shift_dirs = sorted(path for path in data_dir.iterdir() if path.is_dir())
            for shift_dir in shift_dirs:
                shift_id = shift_dir.name
                for table in (
                    "jobs",
                    "operations",
                    "dispatch_events",
                    "robot_state_raw",
                    "robot_state_cleaned",
                ):
                    matches = list(shift_dir.glob(f"*_{table}.parquet"))
                    if len(matches) != 1:
                        raise SystemExit(
                            f"Expected one {table} Parquet file in {shift_dir}, "
                            f"found {len(matches)}."
                        )
                    load_parquet(cursor, matches[0], table, shift_id)

            for table in ("kits", "qa"):
                path = data_dir / f"{table}.parquet"
                if not path.is_file():
                    raise SystemExit(f"Dataset file does not exist: {path}")
                load_parquet(cursor, path, table)

    print("Dataset load complete.")


if __name__ == "__main__":
    main()
