"""S3 access. AWS_ENDPOINT_URL points boto3 at LocalStack when running locally."""
import os
from datetime import UTC, datetime
from uuid import uuid4

import boto3

from app.core.transactions import Transaction, dedupe, parse_csv


def _bucket() -> str:
    return os.environ["BUCKET_NAME"]


def put(key: str, text: str) -> None:
    boto3.client("s3").put_object(Bucket=_bucket(), Key=key, Body=text.encode())


def save_upload(text: str) -> str:
    key = f"uploads/{datetime.now(UTC):%Y%m%dT%H%M%S%f}-{uuid4().hex}.csv"
    put(key, text)
    return key


def read_uploads() -> list[str]:
    """All uploaded files, oldest first."""
    s3 = boto3.client("s3")
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=_bucket(), Prefix="uploads/")
    keys = sorted(o["Key"] for page in pages for o in page.get("Contents", []))
    return [s3.get_object(Bucket=_bucket(), Key=k)["Body"].read().decode() for k in keys]


def load_transactions() -> list[Transaction]:
    return dedupe(row for text in read_uploads() for row in parse_csv(text))
