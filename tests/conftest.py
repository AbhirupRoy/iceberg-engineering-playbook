"""Shared pytest configuration and fixtures for the Iceberg labs.

This module is discovered automatically by pytest. Fixtures defined here
can be requested by tests in this directory and its subdirectories without
re-importing them in every test module.
"""

from __future__ import annotations

import pytest

from iceberg_lab.config import DEFAULT_CONFIG


@pytest.fixture(scope="session")
def lab_context() -> dict[str, str]:
    """Provide shared LAB-01 catalog and storage configuration.

    Session scope means pytest creates this small configuration object once
    per test run and reuses it. It contains connection metadata only; it does
    not start Docker services or create a Spark session.
    """

    return {
        "warehouse_uri": DEFAULT_CONFIG.warehouse_uri,
        "s3_endpoint": DEFAULT_CONFIG.s3_endpoint,
        "catalog_name": DEFAULT_CONFIG.default_catalog,
        "namespace": "default",
    }
