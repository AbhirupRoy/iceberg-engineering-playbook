#!/usr/bin/env python3
"""Validate connectivity and access to the LAB-01 RustFS object store.

RustFS provides an S3-compatible API for this local lab. The AWS SDK
(boto3) is used as an S3 client; using that SDK does not mean the lab
connects to AWS. The endpoint is explicitly directed to the local service.
"""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

import boto3

from iceberg_lab.config import DEFAULT_CONFIG


def get_warehouse_bucket() -> str:
    """Extract and validate the bucket name from the configured warehouse URI.

    Iceberg's warehouse URI is expressed as s3://bucket/. The bucket is the
    netloc portion of that URI; the object-store HTTP endpoint is configured
    separately. Keeping these two values separate mirrors how Iceberg's
    S3FileIO addresses storage.
    """

    parsed = urlparse(DEFAULT_CONFIG.warehouse_uri)

    if parsed.scheme != "s3" or not parsed.netloc:
        raise ValueError(
            "Invalid warehouse URI: "
            f"{DEFAULT_CONFIG.warehouse_uri}. Expected s3://bucket/."
        )

    return parsed.netloc


def create_s3_client(endpoint: str) -> Any:
    """Create a boto3 S3 client that talks to the supplied RustFS endpoint.

    Credentials are read from environment variables rather than embedded in
    source code. The local Compose .env file is not automatically loaded by
    Python; the caller must export/load those values before running scripts.
    """

    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")

    if not access_key or not secret_key:
        raise RuntimeError(
            "RustFS credentials are missing. "
            "Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY."
        )

    return boto3.client(
        "s3",
        # Direct boto3 to RustFS. Without this endpoint, boto3 would use
        # normal AWS endpoint resolution and the validation would be wrong.
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        # S3-compatible implementations commonly accept a region value even
        # when no AWS region exists. This is the local lab's default.
        region_name=os.getenv("AWS_REGION", "us-east-1"),
    )


def validate_rustfs(endpoint: str | None = None) -> bool:
    """Validate endpoint syntax, bucket access, and object-list permission.

    The function returns False for validation or service errors so it can be
    used by both command-line startup checks and other Python code. The CLI
    entry point converts that result into a non-zero process exit code.
    """

    target = endpoint or DEFAULT_CONFIG.s3_endpoint
    parsed_endpoint = urlparse(target)

    print("=" * 64)
    print("RUSTFS STORAGE VALIDATION")
    print("=" * 64)
    print(f"Endpoint: {target}")

    # Reject malformed or unsupported endpoint URLs before making a network
    # request. HTTPS is accepted as well as HTTP for future secure setups.
    if parsed_endpoint.scheme not in ("http", "https") or not parsed_endpoint.netloc:
        print("FAILED: Invalid S3 endpoint URL.")
        return False

    try:
        bucket = get_warehouse_bucket()
        print(f"Warehouse bucket: {bucket}")

        s3_client = create_s3_client(target)

        # HEAD verifies that the bucket exists and that these credentials
        # have permission to access its bucket-level metadata.
        s3_client.head_bucket(Bucket=bucket)
        print("Bucket accessibility: SUCCESS")

        # ListObjectsV2 separately verifies listing permission. MaxKeys=1
        # deliberately limits the response: the count printed below is the
        # number returned in this sample page, NOT the bucket's total count.
        response = s3_client.list_objects_v2(
            Bucket=bucket,
            MaxKeys=1,
        )

        print("Bucket listing: SUCCESS")
        print(
            "Objects returned:",
            len(response.get("Contents", [])),
        )

        print("\nRustFS validation: SUCCESS")
        return True

    except Exception as exc:
        # Keep the exception class and message visible: AccessDenied,
        # connection failures, missing buckets, and bad credentials require
        # different troubleshooting steps.
        print(
            "\nRustFS validation: FAILED",
            f"\nError: {type(exc).__name__}: {exc}",
        )
        return False


if __name__ == "__main__":
    # A shell script or Make target can reliably detect failure from the
    # process exit status; printing "FAILED" alone would still exit with 0.
    ok = validate_rustfs()
    print("RustFS validation status:", "OK" if ok else "FAILED")

    if not ok:
        raise SystemExit(1)
