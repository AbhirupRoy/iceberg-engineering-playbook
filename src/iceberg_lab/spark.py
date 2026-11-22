"""Create Spark sessions consistently for the Apache Iceberg learning labs.

Spark is installed and executed on the Ubuntu host in this project. Docker
runs the supporting services (RustFS and catalog servers), not the Spark
driver. Keeping session creation here ensures every lab uses the same
Iceberg extensions, catalog definitions, and local execution settings.
"""

from __future__ import annotations

import os
from pathlib import Path

from pyspark.sql import SparkSession

from iceberg_lab.config import DEFAULT_CONFIG


def _configure_spark_conf_dir() -> Path:
    """Locate and validate the directory containing spark-defaults.conf.

    Spark reads spark-defaults.conf during SparkContext initialization.
    SPARK_CONF_DIR tells Spark where that file lives. We honour a caller's
    explicit setting (useful for alternate lab configurations); otherwise
    we derive the repository's standard config/spark directory from this
    module's location.

    Validation happens before creating the SparkSession so a missing or
    misspelled configuration path produces a direct, actionable error.
    """

    # spark.py is in <repo>/src/iceberg_lab/. Moving up two levels reaches
    # the repository root without relying on the shell's current directory.
    project_root = Path(__file__).resolve().parents[2]
    default_conf_dir = project_root / "config" / "spark"

    # setdefault preserves an environment value supplied by the user or
    # Makefile. It only sets the project default when SPARK_CONF_DIR is absent.
    configured_conf_dir = os.environ.setdefault(
        "SPARK_CONF_DIR",
        str(default_conf_dir),
    )

    # expanduser supports paths such as ~/spark-conf; resolve gives Spark a
    # normalized absolute path and makes validation independent of cwd.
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

    Iceberg runtime JARs, SQL extensions, catalog settings, and RustFS
    connectivity are intentionally kept in spark-defaults.conf. This
    factory adds only settings that belong to the individual application
    and the project's host-local execution model.

    SparkSession.builder.getOrCreate() may return an existing session in
    the same Python process. Spark configuration that must be applied
    before the SparkContext starts should therefore remain in the
    configuration file and be validated before the first session is made.
    """

    # Fail early rather than creating a session with an unnamed application.
    if not app_name or not app_name.strip():
        raise ValueError("app_name must be a non-empty string.")

    # Spark reads SPARK_CONF_DIR as part of startup. Calling this first also
    # catches missing configuration before a JVM/SparkContext is launched.
    _configure_spark_conf_dir()

    spark = (
        SparkSession.builder
        .appName(app_name)
        # local[*] uses the host's available logical CPU cores. This is a
        # single-machine learning setup, not a distributed Spark cluster.
        .master("local[*]")
        # Select the REST-backed "demo" catalog unless a lab explicitly
        # addresses another configured catalog in its SQL statements.
        .config(
            "spark.sql.defaultCatalog",
            DEFAULT_CONFIG.default_catalog,
        )
        .getOrCreate()
    )

    # Reduce routine Spark log noise while retaining warnings and errors.
    # Callers can override this for debugging by passing another log level.
    spark.sparkContext.setLogLevel(log_level)

    return spark
