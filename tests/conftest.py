"""Shared pytest configuration and fixtures for the Iceberg labs."""

from __future__ import annotations

import pytest

from iceberg_lab.config import DEFAULT_CONFIG


@pytest.fixture(scope="session")
def lab_context() -> dict[str, str]:
    """Provide shared LAB-01 catalog and storage configuration."""

    return {
        "warehouse_uri": DEFAULT_CONFIG.warehouse_uri,
        "s3_endpoint": DEFAULT_CONFIG.s3_endpoint,
        "catalog_name": DEFAULT_CONFIG.default_catalog,
        "namespace": "default",
    }