"""Configuration values used by the Iceberg lab."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LabConfig:
    warehouse_path: str = "/tmp/warehouse"
    default_catalog: str = "demo"
    s3_endpoint: str = "http://localhost:9000"
    nessie_endpoint: str = "http://localhost:19120"


DEFAULT_CONFIG = LabConfig()
