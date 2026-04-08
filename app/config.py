"""
Application configuration - reads from environment variables.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # AWS Configuration
    aws_region: str = "us-east-1"
    aws_access_key_id: str = "test"
    aws_secret_access_key: str = "test"  # noqa: S105 - default for LocalStack only
    aws_endpoint_url: str | None = None  # Set to LocalStack URL for local dev

    # DynamoDB
    dynamodb_table_name: str = "prima-users"

    # S3
    s3_bucket_name: str = "prima-tech-challenge"

    # App
    app_env: str = "production"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
