
"""Integration tests for the physical Iceberg customer table."""

from __future__ import annotations

import json
import os
from urllib.parse import urlparse

import boto3
import pytest

from iceberg_lab.config import DEFAULT_CONFIG

TABLE_PREFIX = "default/customer/"
EXPECTED_FORMAT_VERSION = 2


@pytest.fixture(scope="module")
def s3_client():
    """Create an S3 client connected to the local RustFS service."""

    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")

    if not access_key or not secret_key:
        pytest.fail(
            "RustFS credentials are missing. "
            "Load infrastructure/docker/.env before running integration tests."
        )

    return boto3.client(
        "s3",
        endpoint_url=DEFAULT_CONFIG.s3_endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=os.getenv("AWS_REGION", "us-east-1"),
    )


@pytest.fixture(scope="module")
def warehouse_bucket() -> str:
    """Extract the bucket name from the configured warehouse URI."""

    parsed = urlparse(DEFAULT_CONFIG.warehouse_uri)

    if parsed.scheme != "s3" or not parsed.netloc:
        pytest.fail(
            f"Invalid warehouse URI: {DEFAULT_CONFIG.warehouse_uri}"
        )

    return parsed.netloc


@pytest.fixture(scope="module")
def current_metadata(s3_client, warehouse_bucket):
    """Read the latest Iceberg table metadata JSON from RustFS."""

    paginator = s3_client.get_paginator("list_objects_v2")

    metadata_objects = []

    for page in paginator.paginate(
        Bucket=warehouse_bucket,
        Prefix=f"{TABLE_PREFIX}metadata/",
    ):
        for obj in page.get("Contents", []):
            key = obj["Key"]

            if (
                key.endswith(".metadata.json")
                and not key.split("/")[-1].startswith("version-hint")
            ):
                metadata_objects.append(obj)

    if not metadata_objects:
        pytest.fail(
            f"No Iceberg metadata JSON found under "
            f"s3://{warehouse_bucket}/{TABLE_PREFIX}metadata/"
        )

    latest_metadata_object = max(
        metadata_objects,
        key=lambda obj: obj["LastModified"],
    )

    response = s3_client.get_object(
        Bucket=warehouse_bucket,
        Key=latest_metadata_object["Key"],
    )

    metadata = json.loads(response["Body"].read())

    return metadata


@pytest.mark.integration
def test_customer_table_metadata_uses_format_v2(current_metadata):
    """Verify that the physical Iceberg metadata declares format version 2."""

    assert current_metadata["format-version"] == EXPECTED_FORMAT_VERSION


@pytest.mark.integration
def test_customer_table_metadata_contains_table_uuid(current_metadata):
    """Verify that Iceberg metadata contains a valid table UUID."""

    table_uuid = current_metadata["table-uuid"]

    assert isinstance(table_uuid, str)
    assert len(table_uuid) == 36


@pytest.mark.integration
def test_customer_table_metadata_has_current_snapshot(current_metadata):
    """Verify that the table has a committed current snapshot."""

    current_snapshot_id = current_metadata["current-snapshot-id"]

    assert isinstance(current_snapshot_id, int)
    assert current_snapshot_id > 0

    snapshots = current_metadata["snapshots"]

    assert any(
        snapshot["snapshot-id"] == current_snapshot_id
        for snapshot in snapshots
    )


@pytest.mark.integration
def test_customer_table_metadata_has_schema_and_partition_spec(
    current_metadata,
):
    """Verify that the table metadata contains its schema and partition spec."""

    assert current_metadata["schemas"]
    assert current_metadata["partition-specs"]

    schema = current_metadata["schemas"][-1]

    field_names = {
        field["name"]
        for field in schema["fields"]
    }

    assert {
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "signup_ts",
        "is_active",
    }.issubset(field_names)

    partition_spec = current_metadata["partition-specs"][-1]

    assert partition_spec["fields"]
    assert any(
        field["transform"].startswith("day")
        for field in partition_spec["fields"]
    )
