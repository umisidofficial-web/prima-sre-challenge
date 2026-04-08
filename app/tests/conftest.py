"""
Shared pytest fixtures for API tests.
Uses moto to mock AWS services - no real AWS calls are made.
"""

import os

import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

# Set dummy AWS credentials BEFORE importing the app
os.environ.update(
    {
        "AWS_DEFAULT_REGION": "us-east-1",
        "AWS_ACCESS_KEY_ID": "testing",
        "AWS_SECRET_ACCESS_KEY": "testing",
        "AWS_SECURITY_TOKEN": "testing",
        "AWS_SESSION_TOKEN": "testing",
        "DYNAMODB_TABLE_NAME": "prima-users-test",
        "S3_BUCKET_NAME": "prima-test-bucket",
    }
)

from app.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402 - must come after env vars

TABLE_NAME = "prima-users-test"
BUCKET_NAME = "prima-test-bucket"


@pytest.fixture(scope="function")
def aws_credentials():
    """Mocked AWS credentials for moto."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


@pytest.fixture(scope="function")
def dynamodb_table(aws_credentials):
    """Create a mocked DynamoDB table."""
    with mock_aws():
        client = boto3.resource("dynamodb", region_name="us-east-1")
        table = client.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "email", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "email", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        yield table


@pytest.fixture(scope="function")
def s3_bucket(aws_credentials):
    """Create a mocked S3 bucket."""
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket=BUCKET_NAME)
        yield client


@pytest.fixture(scope="function")
def test_client(dynamodb_table, s3_bucket):
    """
    Test client with all AWS services mocked.
    Services are mocked at the boto3 level via moto.
    """
    app = create_app()
    # Override settings cache for tests
    get_settings.cache_clear()
    with TestClient(app) as client:
        yield client


@pytest.fixture
def sample_avatar() -> bytes:
    """Minimal 1x1 PNG image bytes."""
    return (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
        b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00"
        b"\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18"
        b"\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
    )
