"""
Pydantic models for request/response validation.
"""

from pydantic import BaseModel, EmailStr, field_validator


class UserCreate(BaseModel):
    """Request model for creating a new user."""

    name: str
    email: EmailStr

    @field_validator("name")
    @classmethod
    def name_must_not_be_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name must not be empty")
        if len(v) > 100:
            raise ValueError("Name must be 100 characters or fewer")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "Test User",
                "email": "test-user@prima.it",
            }
        }
    }


class UserResponse(BaseModel):
    """Response model for a user."""

    name: str
    email: str
    avatar_url: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "Test User",
                "email": "test-user@prima.it",
                "avatar_url": "https://prima-tech-challenge.s3.us-east-1.amazonaws.com/test-avatar.png",
            }
        }
    }


class ErrorResponse(BaseModel):
    """Standard error response."""

    detail: str
