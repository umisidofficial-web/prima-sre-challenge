"""
DynamoDB service - handles all interactions with AWS DynamoDB.
"""

import logging
from typing import Any

import boto3
from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError

from app.config import get_settings

logger = logging.getLogger(__name__)


class DynamoDBService:
    """Encapsulates DynamoDB table operations."""

    def __init__(self):
        settings = get_settings()
        kwargs = {
            "region_name": settings.aws_region,
            "aws_access_key_id": settings.aws_access_key_id,
            "aws_secret_access_key": settings.aws_secret_access_key,
        }
        if settings.aws_endpoint_url:
            kwargs["endpoint_url"] = settings.aws_endpoint_url

        self._dynamodb = boto3.resource("dynamodb", **kwargs)
        self._table_name = settings.dynamodb_table_name
        self._table = self._dynamodb.Table(self._table_name)

    def get_all_users(self) -> list[dict[str, Any]]:
        """
        Scan and return all users from the DynamoDB table.
        Returns a list of user dicts with keys: name, email, avatar_url.
        """
        try:
            response = self._table.scan()
            items = response.get("Items", [])

            # Handle DynamoDB pagination
            while "LastEvaluatedKey" in response:
                response = self._table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
                items.extend(response.get("Items", []))

            logger.info("Retrieved %d users from DynamoDB", len(items))
            return items

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            logger.error("DynamoDB error getting users: %s - %s", error_code, e)
            raise RuntimeError(f"Database error: {error_code}") from e

    def put_user(self, name: str, email: str, avatar_url: str) -> dict[str, Any]:
        """
        Insert or replace a user record in DynamoDB.
        Email is used as the primary key (partition key).
        """
        item = {
            "email": email,
            "name": name,
            "avatar_url": avatar_url,
        }
        try:
            self._table.put_item(
                Item=item,
                ConditionExpression=Attr("email").not_exists(),
            )
            logger.info("Created user with email=%s", email)
            return item

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            if error_code == "ConditionalCheckFailedException":
                logger.warning("User already exists: email=%s", email)
                raise ValueError(f"User with email '{email}' already exists") from e
            logger.error("DynamoDB error putting user: %s - %s", error_code, e)
            raise RuntimeError(f"Database error: {error_code}") from e


def get_dynamodb_service() -> DynamoDBService:
    """FastAPI dependency injection factory."""
    return DynamoDBService()
