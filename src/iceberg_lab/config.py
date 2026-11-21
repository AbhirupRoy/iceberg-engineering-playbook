"""Configuration values used by the Apache Iceberg engineering labs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class CatalogConfig:
    """Configuration for an Iceberg catalog."""

    name: str
    catalog_type: Literal["rest", "nessie"]
    uri: str


@dataclass(frozen=True)
class LabConfig:
    """Shared configuration for the Iceberg learning environment."""

    # Object storage
    warehouse_uri: str = "s3://warehouse/"
    s3_endpoint: str = "http://localhost:9000"

    # Active Spark catalog for LAB-01
    default_catalog: str = "demo"

    # Catalog definitions
    catalogs: tuple[CatalogConfig, ...] = (
        CatalogConfig(
            name="demo",
            catalog_type="rest",
            uri="http://localhost:8181",
        ),
        CatalogConfig(
            name="nessie",
            catalog_type="nessie",
            uri="http://localhost:19120",
        ),
    )

    def get_catalog(self, name: str) -> CatalogConfig:
        """Return a catalog configuration by name."""

        for catalog in self.catalogs:
            if catalog.name == name:
                return catalog

        available = ", ".join(catalog.name for catalog in self.catalogs)

        raise ValueError(
            f"Unknown catalog '{name}'. Available catalogs: {available}"
        )


DEFAULT_CONFIG = LabConfig()