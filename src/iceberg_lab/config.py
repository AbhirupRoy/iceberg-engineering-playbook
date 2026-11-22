"""Central configuration model shared by the Apache Iceberg learning labs.

This module deliberately keeps environment-specific values in one place.
Spark setup, table scripts, and storage-validation utilities import this
configuration instead of independently hard-coding catalog and warehouse
locations. That reduces configuration drift as the labs grow.

LAB-01 runs entirely on the local machine and Docker network: Spark runs on
the host, while RustFS and the catalog services run in containers. The
host-facing endpoints below are therefore intentional.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class CatalogConfig:
    """Describe one catalog connection used by the learning environment.

    A catalog stores the table's current metadata pointer and coordinates
    table commits. It does not store the Parquet data files themselves;
    those are written to the configured object-storage warehouse.

    Attributes:
        name: Short catalog name used in Spark SQL identifiers.
        catalog_type: Catalog implementation family. The Literal type keeps
            the supported values explicit and helps catch spelling mistakes.
        uri: Host-accessible service endpoint used by Spark in local mode.
    """

    name: str
    catalog_type: Literal["rest", "nessie"]
    uri: str


@dataclass(frozen=True)
class LabConfig:
    """Immutable settings shared across the Iceberg engineering labs.

    The dataclass is frozen so a script cannot accidentally mutate shared
    configuration midway through a run. If a later lab needs different
    endpoints, create a separate configuration instance rather than
    silently changing the defaults used by other scripts.

    The values are defaults for this pinned local lab, not credentials.
    Authentication secrets are supplied through environment variables and
    must not be committed to the repository.
    """

    # Object storage is exposed by RustFS on the host at port 9000. Iceberg
    # tables use the s3:// URI scheme even though no AWS service is involved.
    # The bucket name is the first path component after s3://.
    warehouse_uri: str = "s3://warehouse/"
    s3_endpoint: str = "http://localhost:9000"

    # Spark uses the catalog named "demo" by default. In LAB-01, "demo"
    # points to the Apache Iceberg REST fixture; Nessie is configured as a
    # separate catalog so we can compare catalog behaviour deliberately.
    default_catalog: str = "demo"

    # Keep catalog definitions together so scripts can resolve a catalog by
    # its logical name. A tuple prevents callers from adding/removing entries
    # accidentally; each CatalogConfig is immutable as well.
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
        """Return the configured catalog or explain which names are valid.

        This method centralizes lookup and produces a useful error at the
        point of configuration use, rather than allowing a later Spark
        operation to fail with a less obvious missing-catalog error.
        """

        for catalog in self.catalogs:
            if catalog.name == name:
                return catalog

        available = ", ".join(catalog.name for catalog in self.catalogs)

        raise ValueError(
            f"Unknown catalog '{name}'. Available catalogs: {available}"
        )


# Shared default instance imported by the lab scripts. Because LabConfig and
# CatalogConfig are frozen, reusing this object does not introduce mutable
# global configuration state.
DEFAULT_CONFIG = LabConfig()
