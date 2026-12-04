"""Apply idempotent SQL migrations under database/migrations to the configured DB."""
from __future__ import annotations

from pathlib import Path

import psycopg2

from moroop_mcp.config import database_dsn


ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = ROOT / "database" / "migrations"


def main() -> None:
    files = sorted(MIGRATIONS.glob("*.sql"))
    if not files:
        print("No SQL migrations found.")
        return
    with psycopg2.connect(database_dsn()) as connection:
        with connection.cursor() as cursor:
            for path in files:
                cursor.execute(path.read_text(encoding="utf-8"))
                print(f"Applied {path.name}")


if __name__ == "__main__":
    main()
