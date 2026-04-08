"""
Users router - GET /users and POST /user endpoints.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.models.user import ErrorResponse, UserCreate, UserResponse
from app.services.dynamodb_service import DynamoDBService, get_dynamodb_service
from app.services.s3_service import S3Service, get_s3_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Users"])

MAX_AVATAR_SIZE = 5 * 1024 * 1024  # 5 MB


@router.get(
    "/users",
    response_model=list[UserResponse],
    summary="List all users",
    responses={
        200: {"description": "List of all users"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def get_users(
    db: Annotated[DynamoDBService, Depends(get_dynamodb_service)],
) -> list[UserResponse]:
    """
    Retrieve a list of all registered users.
    Each user includes their name, email, and avatar URL.
    """
    try:
        items = db.get_all_users()
        return [
            UserResponse(
                name=item["name"],
                email=item["email"],
                avatar_url=item["avatar_url"],
            )
            for item in items
        ]
    except RuntimeError as e:
        logger.error("Error fetching users: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.post(
    "/user",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user",
    responses={
        201: {"description": "User created successfully"},
        400: {"model": ErrorResponse, "description": "Invalid request"},
        409: {"model": ErrorResponse, "description": "User already exists"},
        422: {"model": ErrorResponse, "description": "Validation error"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def create_user(
    name: Annotated[str, Form(description="User's full name")],
    email: Annotated[str, Form(description="User's email address")],
    avatar: Annotated[UploadFile, File(description="Avatar image (JPEG, PNG, GIF, WebP)")],
    db: Annotated[DynamoDBService, Depends(get_dynamodb_service)],
    s3: Annotated[S3Service, Depends(get_s3_service)],
) -> UserResponse:
    """
    Create a new user with an avatar image.

    Accepts multipart/form-data with:
    - `name`: User's full name
    - `email`: User's email address (must be unique)
    - `avatar`: Avatar image file (JPEG, PNG, GIF or WebP, max 5 MB)
    """
    # Validate user fields via Pydantic
    try:
        user_data = UserCreate(name=name, email=email)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    # Validate avatar content type
    content_type = avatar.content_type or "application/octet-stream"
    allowed = {"image/jpeg", "image/png", "image/gif", "image/webp"}
    if content_type not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{content_type}'. Allowed: {', '.join(sorted(allowed))}",
        )

    # Read avatar bytes and enforce size limit
    avatar_bytes = await avatar.read(MAX_AVATAR_SIZE + 1)
    if len(avatar_bytes) > MAX_AVATAR_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Avatar file exceeds maximum size of {MAX_AVATAR_SIZE // (1024 * 1024)} MB",
        )

    import io

    # Upload avatar to S3
    try:
        avatar_url = s3.upload_avatar(
            file_obj=io.BytesIO(avatar_bytes),
            filename=avatar.filename or "avatar",
            content_type=content_type,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except RuntimeError as e:
        logger.error("S3 upload failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload avatar. Please try again.",
        ) from e

    # Persist user to DynamoDB
    try:
        item = db.put_user(
            name=user_data.name,
            email=str(user_data.email),
            avatar_url=avatar_url,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        ) from e
    except RuntimeError as e:
        logger.error("DynamoDB write failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save user. Please try again.",
        ) from e

    return UserResponse(
        name=item["name"],
        email=item["email"],
        avatar_url=item["avatar_url"],
    )
