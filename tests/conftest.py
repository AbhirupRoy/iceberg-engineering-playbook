"""Shared pytest configuration for the lab."""

import pytest


@pytest.fixture(scope="session")
def lab_context():
    return {
        "warehouse_path": "/tmp/warehouse",
        "catalog_name": "demo",
        "namespace": "default",
    }
