
#!/usr/bin/env python3

"""Validate connectivity and access to the RustFS S3-compatible storage."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

import boto3

from iceberg_lab.config import DEFAULT_CONFIG


def get_warehouse_bucket() -> str:
    """Extract and validate the bucket name from the warehouse URI."""

    parsed = urlparse(DEFAULT_CONFIG.warehouse_uri)

    if parsed.scheme != "s3" or not parsed.netloc:
        raise ValueError(
            "Invalid warehouse URI: "
            f"{DEFAULT_CONFIG.warehouse_uri}. Expected s3://bucket/."
        )

    return parsed.netloc


def create_s3_client(endpoint: str) -> Any:
    """Create an S3 client configured for the RustFS endpoint."""

    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")

    if not access_key or not secret_key:
        raise RuntimeError(
            "RustFS credentials are missing. "
            "Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY."
        )

    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=os.getenv("AWS_REGION", "us-east-1"),
    )


def validate_rustfs(endpoint: str | None = None) -> bool:
    """Validate RustFS connectivity and warehouse bucket access."""

    target = endpoint or DEFAULT_CONFIG.s3_endpoint
    parsed_endpoint = urlparse(target)

    print("=" * 64)
    print("RUSTFS STORAGE VALIDATION")
    print("=" * 64)
    print(f"Endpoint: {target}")

    if parsed_endpoint.scheme not in ("http", "https") or not parsed_endpoint.netloc:
        print("FAILED: Invalid S3 endpoint URL.")
        return False

    try:
        bucket = get_warehouse_bucket()
        print(f"Warehouse bucket: {bucket}")

        s3_client = create_s3_client(target)

        # Verify that the bucket exists and the credentials can access it.
        s3_client.head_bucket(Bucket=bucket)
        print("Bucket accessibility: SUCCESS")

        # Verify that the bucket supports object listing.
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
        print(
            "\nRustFS validation: FAILED",
            f"\nError: {type(exc).__name__}: {exc}",
        )
        return False


if __name__ == "__main__":
    ok = validate_rustfs()
    print("RustFS validation status:", "OK" if ok else "FAILED")

    if not ok:
        raise SystemExit(1)
