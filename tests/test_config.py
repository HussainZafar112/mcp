import os
import unittest
from unittest.mock import patch

from psycopg2.extensions import parse_dsn

from moroop_mcp.config import database_dsn


class DatabaseConfigTests(unittest.TestCase):
    def test_database_url_preserves_options_and_forces_utc_session_timezone(self):
        with patch.dict(os.environ, {
            "DATABASE_URL": "host=db.example dbname=moroop user=test password=not-a-secret options='-c application_name=unit-test'",
        }, clear=False):
            parameters = parse_dsn(database_dsn())
        self.assertIn("application_name=unit-test", parameters["options"])
        self.assertIn("timezone=UTC", parameters["options"])

    def test_component_database_settings_use_utc(self):
        with patch.dict(os.environ, {
            "DATABASE_URL": "",
            "PGHOST": "db.example",
            "PGPORT": "5432",
            "PGDATABASE": "moroop",
            "PGUSER": "test",
            "PGPASSWORD": "not-a-secret",
        }, clear=False):
            parameters = parse_dsn(database_dsn())
        self.assertEqual(parameters["host"], "db.example")
        self.assertIn("timezone=UTC", parameters["options"])


if __name__ == "__main__":
    unittest.main()
