"""Shared SparkSession factory for the Apache Iceberg engineering labs."""

from __future__ import annotations

import os
from pathlib import Path

from pyspark.sql import SparkSession

from iceberg_lab.config import DEFAULT_CONFIG


def _configure_spark_conf_dir() -> Path:
    """Locate and validate the directory containing spark-defaults.conf."""

    project_root = Path(__file__).resolve().parents[2]
    default_conf_dir = project_root / "config" / "spark"

    # Respect an explicitly configured directory; otherwise use this project.
    configured_conf_dir = os.environ.setdefault(
        "SPARK_CONF_DIR",
        str(default_conf_dir),
    )

    conf_dir = Path(configured_conf_dir).expanduser().resolve()
    defaults_file = conf_dir / "spark-defaults.conf"

    if not defaults_file.is_file():
        raise FileNotFoundError(
            "Spark configuration file not found: "
            f"{defaults_file}. Check the SPARK_CONF_DIR environment variable."
        )

    return conf_dir


def create_spark_session(
    app_name: str,
    *,
    log_level: str = "WARN",
) -> SparkSession:
    """Create or retrieve a SparkSession configured for the Iceberg labs.

    Spark loads Iceberg, catalog, and object-store settings from
    config/spark/spark-defaults.conf. The factory supplies only the
    application-specific settings and local execution mode.
    """

    if not app_name or not app_name.strip():
        raise ValueError("app_name must be a non-empty string.")

    _configure_spark_conf_dir()

    spark = (
        SparkSession.builder
        .appName(app_name)
        .master("local[*]")
        .config(
            "spark.sql.defaultCatalog",
            DEFAULT_CONFIG.default_catalog,
        )
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel(log_level)

    return spark