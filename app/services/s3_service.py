"""
S3 service - handles avatar image uploads to AWS S3.
"""

import logging
import mimetypes
import uuid
from typing import IO

import boto3
from botocore.exceptions import ClientError

from app.config import get_settings

logger = logging.getLogger(__name__)

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


class S3Service:
    """Encapsulates S3 bucket operations for avatar storage."""

    def __init__(self):
        settings = get_settings()
        kwargs = {
            "region_name": settings.aws_region,
            "aws_access_key_id": settings.aws_access_key_id,
            "aws_secret_access_key": settings.aws_secret_access_key,
        }
        if settings.aws_endpoint_url:
            kwargs["endpoint_url"] = settings.aws_endpoint_url

        self._s3 = boto3.client("s3", **kwargs)
        self._bucket = settings.s3_bucket_name
        self._region = settings.aws_region
        self._endpoint_url = settings.aws_endpoint_url

    def upload_avatar(self, file_obj: IO[bytes], filename: str, content_type: str) -> str:
        """
        Upload an avatar image to S3.

        Args:
            file_obj: File-like object to upload.
            filename: Original filename (used to derive extension).
            content_type: MIME type of the file.

        Returns:
            Public URL of the uploaded object.

        Raises:
            ValueError: If content type is not allowed.
            RuntimeError: On S3 upload failure.
        """
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise ValueError(
                f"Unsupported file type '{content_type}'. "
                f"Allowed types: {', '.join(sorted(ALLOWED_CONTENT_TYPES))}"
            )

        ext = mimetypes.guess_extension(content_type) or ".bin"
        # Normalize jpeg extension
        if ext == ".jpe":
            ext = ".jpg"

        object_key = f"avatars/{uuid.uuid4()}{ext}"

        try:
            self._s3.upload_fileobj(
                file_obj,
                self._bucket,
                object_key,
                ExtraArgs={
                    "ContentType": content_type,
                    "CacheControl": "max-age=86400",
                },
            )
            logger.info("Uploaded avatar to s3://%s/%s", self._bucket, object_key)
            return self._build_url(object_key)

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            logger.error("S3 upload error: %s - %s", error_code, e)
            raise RuntimeError(f"Storage error: {error_code}") from e

    def _build_url(self, object_key: str) -> str:
        """Build the public URL for an S3 object."""
        if self._endpoint_url:
            # LocalStack / custom endpoint URL
            return f"{self._endpoint_url}/{self._bucket}/{object_key}"
        return f"https://{self._bucket}.s3.{self._region}.amazonaws.com/{object_key}"


def get_s3_service() -> S3Service:
    """FastAPI dependency injection factory."""
    return S3Service()
