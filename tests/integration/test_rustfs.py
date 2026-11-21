
"""Integration tests for the RustFS S3-compatible object store."""

from __future__ import annotations

import os

import boto3
import pytest

from iceberg_lab.config import DEFAULT_CONFIG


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
    """Return the configured warehouse bucket name."""

    from urllib.parse import urlparse

    parsed = urlparse(DEFAULT_CONFIG.warehouse_uri)

    if parsed.scheme != "s3" or not parsed.netloc:
        pytest.fail(
            f"Invalid warehouse URI: {DEFAULT_CONFIG.warehouse_uri}"
        )

    return parsed.netloc


def test_rustfs_endpoint_is_accessible(s3_client):
    """Verify that the RustFS S3 endpoint accepts authenticated requests."""

    response = s3_client.list_buckets()

    assert "Buckets" in response


def test_warehouse_bucket_exists(s3_client, warehouse_bucket):
    """Verify that the configured warehouse bucket exists and is accessible."""

    response = s3_client.head_bucket(Bucket=warehouse_bucket)

    assert response["ResponseMetadata"]["HTTPStatusCode"] == 200


def test_warehouse_bucket_supports_object_listing(
    s3_client,
    warehouse_bucket,
):
    """Verify that objects can be listed from the warehouse bucket."""

    response = s3_client.list_objects_v2(
        Bucket=warehouse_bucket,
        MaxKeys=1,
    )

    assert response["ResponseMetadata"]["HTTPStatusCode"] == 200
    assert response["KeyCount"] >= 0


def test_customer_table_objects_exist(s3_client, warehouse_bucket):
    """Verify that the LAB-01 customer table has physical objects in RustFS."""

    prefix = "default/customer/"

    response = s3_client.list_objects_v2(
        Bucket=warehouse_bucket,
        Prefix=prefix,
        MaxKeys=1,
    )

    assert response["KeyCount"] > 0, (
        f"No objects found under s3://{warehouse_bucket}/{prefix}"
    )
