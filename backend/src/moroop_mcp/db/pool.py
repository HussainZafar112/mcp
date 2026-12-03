from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool


class PostgresDatabase:
    """Small read-only query facade over a thread-safe PostgreSQL pool."""

    def __init__(self, dsn: str, min_connections: int = 1, max_connections: int = 8) -> None:
        self._pool = ThreadedConnectionPool(min_connections, max_connections, dsn)

    @contextmanager
    def connection(self) -> Iterator[Any]:
        conn = self._pool.getconn()
        try:
            conn.set_session(readonly=True, autocommit=False)
            yield conn
            conn.rollback()
        except Exception:
            conn.rollback()
            raise
        finally:
            try:
                conn.set_session(readonly=False, autocommit=False)
            finally:
                self._pool.putconn(conn)

    def fetch_all(self, statement: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with self.connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(statement, params)
                return [dict(row) for row in cursor.fetchall()]

    def fetch_one(self, statement: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        with self.connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(statement, params)
                row = cursor.fetchone()
                return dict(row) if row else None

    def close(self) -> None:
        self._pool.closeall()
