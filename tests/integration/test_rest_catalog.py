
"""Integration tests for the Apache Iceberg REST Catalog."""

from __future__ import annotations

import pytest

from iceberg_lab.spark import create_spark_session

CATALOG_NAME = "demo"
NAMESPACE = "default"
TABLE_NAME = f"{CATALOG_NAME}.{NAMESPACE}.customer"
EXPECTED_CUSTOMER_IDS = [1, 2, 3]


@pytest.fixture(scope="module")
def spark():
    """Create a Spark session connected to the REST Catalog."""

    session = create_spark_session(
        app_name="LAB-01-REST-Catalog-Integration-Tests",
    )

    yield session

    session.stop()


@pytest.mark.integration
def test_rest_catalog_configuration(spark):
    """Verify that Spark is configured to use the REST Catalog."""

    assert spark.conf.get(
        f"spark.sql.catalog.{CATALOG_NAME}.type"
    ) == "rest"

    assert spark.conf.get(
        f"spark.sql.catalog.{CATALOG_NAME}.uri"
    ) == "http://localhost:8181"


@pytest.mark.integration
def test_default_namespace_exists(spark):
    """Verify that the default namespace is registered in the catalog."""

    namespaces = {
        row.namespace
        for row in spark.sql(
            f"SHOW NAMESPACES IN {CATALOG_NAME}"
        ).collect()
    }

    assert NAMESPACE in namespaces


@pytest.mark.integration
def test_customer_table_is_registered(spark):
    """Verify that the customer table is registered in the REST Catalog."""

    assert spark.catalog.tableExists(TABLE_NAME)


@pytest.mark.integration
def test_customer_table_is_readable(spark):
    """Verify that the registered Iceberg table can be queried."""

    customers = spark.table(TABLE_NAME)

    assert customers.count() == len(EXPECTED_CUSTOMER_IDS)

    actual_ids = [
        row.customer_id
        for row in customers.select("customer_id")
        .orderBy("customer_id")
        .collect()
    ]

    assert actual_ids == EXPECTED_CUSTOMER_IDS


@pytest.mark.integration
def test_customer_table_uses_iceberg_format_v2(spark):
    """Verify that the customer table uses Iceberg format version 2."""

    properties = {
        row.key: row.value
        for row in spark.sql(
            f"SHOW TBLPROPERTIES {TABLE_NAME}"
        ).collect()
    }

    assert properties.get("format-version") == "2"
