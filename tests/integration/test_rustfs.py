"""Integration tests for the RustFS S3-compatible object store.

These tests exercise the S3 API exposed by the local RustFS container.
They require the Docker services to be running and the credentials from
infrastructure/docker/.env to be present in the test process environment.
"""

from __future__ import annotations

import os
from urllib.parse import urlparse

import boto3
import pytest

from iceberg_lab.config import DEFAULT_CONFIG


@pytest.fixture(scope="module")
def s3_client():
    """Create one S3 client for this test module.

    Module scope avoids repeatedly constructing the same boto3 client.
    The endpoint is RustFS, not AWS; boto3 is simply the S3 protocol client.
    """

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
    """Return the bucket component of the configured s3:// warehouse URI.

    For s3://warehouse/, urlparse places "warehouse" in netloc. Checking the
    scheme and bucket avoids silently issuing requests against an invalid
    or local-filesystem warehouse configuration.
    """

    parsed = urlparse(DEFAULT_CONFIG.warehouse_uri)

    if parsed.scheme != "s3" or not parsed.netloc:
        pytest.fail(
            f"Invalid warehouse URI: {DEFAULT_CONFIG.warehouse_uri}"
        )

    return parsed.netloc


def test_rustfs_endpoint_is_accessible(s3_client):
    """Verify that RustFS accepts an authenticated S3 API request."""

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
    """Verify that the bucket supports object listing.

    MaxKeys=1 deliberately limits the response to a small sample. KeyCount
    can be zero for an empty bucket; this test checks API accessibility, not
    that a particular number of objects exists.
    """

    response = s3_client.list_objects_v2(
        Bucket=warehouse_bucket,
        MaxKeys=1,
    )

    assert response["ResponseMetadata"]["HTTPStatusCode"] == 200
    assert response["KeyCount"] >= 0


def test_customer_table_objects_exist(s3_client, warehouse_bucket):
    """Verify that LAB-01 has written physical objects below the table prefix.

    Iceberg stores metadata JSON, manifest files, and Parquet data files as
    separate objects. This check proves that at least one object exists under
    the customer table's storage location; detailed file-type inspection is
    performed by the lab inspection script and other tests.
    """

    prefix = "default/customer/"

    response = s3_client.list_objects_v2(
        Bucket=warehouse_bucket,
        Prefix=prefix,
        MaxKeys=1,
    )

    assert response["KeyCount"] > 0, (
        f"No objects found under s3://{warehouse_bucket}/{prefix}"
    )
