"""Smoke test for a simple Iceberg table definition."""


def test_iceberg_sql_placeholder():
    ddl = "CREATE TABLE IF NOT EXISTS demo.default.customer USING iceberg"
    assert "iceberg" in ddl.lower()
