"""
Tests for the /users and /user endpoints.
All AWS calls are intercepted by moto (no real AWS resources used).
"""

import io
from unittest.mock import patch

from fastapi import status
from fastapi.testclient import TestClient


class TestGetUsers:
    """Tests for GET /users."""

    def test_get_users_empty(self, test_client: TestClient):
        """Returns an empty list when no users exist."""
        response = test_client.get("/users")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == []

    def test_get_users_returns_list(self, test_client: TestClient, sample_avatar: bytes):
        """Returns all users after one is created."""
        # Create a user first
        test_client.post(
            "/user",
            data={"name": "Test User", "email": "test@prima.it"},
            files={"avatar": ("avatar.png", io.BytesIO(sample_avatar), "image/png")},
        )

        response = test_client.get("/users")
        assert response.status_code == status.HTTP_200_OK
        users = response.json()
        assert len(users) == 1
        assert users[0]["name"] == "Test User"
        assert users[0]["email"] == "test@prima.it"
        assert "avatar_url" in users[0]
        assert users[0]["avatar_url"].startswith("http")

    def test_get_users_schema(self, test_client: TestClient, sample_avatar: bytes):
        """Each user has exactly name, email, and avatar_url fields."""
        test_client.post(
            "/user",
            data={"name": "Schema User", "email": "schema@prima.it"},
            files={"avatar": ("avatar.png", io.BytesIO(sample_avatar), "image/png")},
        )

        response = test_client.get("/users")
        user = response.json()[0]
        assert set(user.keys()) == {"name", "email", "avatar_url"}

    def test_get_users_db_error(self, test_client: TestClient):
        """Returns 500 when DynamoDB raises an error."""
        with patch(
            "app.services.dynamodb_service.DynamoDBService.get_all_users",
            side_effect=RuntimeError("Database error: InternalServerError"),
        ):
            response = test_client.get("/users")
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR


class TestCreateUser:
    """Tests for POST /user."""

    def test_create_user_success(self, test_client: TestClient, sample_avatar: bytes):
        """Creates a user and returns 201 with user data."""
        response = test_client.post(
            "/user",
            data={"name": "New User", "email": "new@prima.it"},
            files={"avatar": ("avatar.png", io.BytesIO(sample_avatar), "image/png")},
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "New User"
        assert data["email"] == "new@prima.it"
        assert "avatar_url" in data

    def test_create_user_avatar_url_is_s3_url(self, test_client: TestClient, sample_avatar: bytes):
        """Avatar URL points to the S3 bucket."""
        response = test_client.post(
            "/user",
            data={"name": "Avatar User", "email": "avatar@prima.it"},
            files={"avatar": ("photo.png", io.BytesIO(sample_avatar), "image/png")},
        )
        assert response.status_code == status.HTTP_201_CREATED
        avatar_url = response.json()["avatar_url"]
        assert "prima-test-bucket" in avatar_url or "s3" in avatar_url

    def test_create_user_missing_name(self, test_client: TestClient, sample_avatar: bytes):
        """Returns 422 when name is missing."""
        response = test_client.post(
            "/user",
            data={"email": "noname@prima.it"},
            files={"avatar": ("avatar.png", io.BytesIO(sample_avatar), "image/png")},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_user_missing_email(self, test_client: TestClient, sample_avatar: bytes):
        """Returns 422 when email is missing."""
        response = test_client.post(
            "/user",
            data={"name": "No Email"},
            files={"avatar": ("avatar.png", io.BytesIO(sample_avatar), "image/png")},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_user_invalid_email(self, test_client: TestClient, sample_avatar: bytes):
        """Returns 422 when email format is invalid."""
        response = test_client.post(
            "/user",
            data={"name": "Bad Email", "email": "not-an-email"},
            files={"avatar": ("avatar.png", io.BytesIO(sample_avatar), "image/png")},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_user_missing_avatar(self, test_client: TestClient):
        """Returns 422 when avatar file is missing."""
        response = test_client.post(
            "/user",
            data={"name": "No Avatar", "email": "noavatar@prima.it"},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_user_invalid_content_type(self, test_client: TestClient):
        """Returns 400 when avatar is not an image type."""
        response = test_client.post(
            "/user",
            data={"name": "PDF User", "email": "pdf@prima.it"},
            files={"avatar": ("doc.pdf", io.BytesIO(b"%PDF"), "application/pdf")},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_duplicate_user(self, test_client: TestClient, sample_avatar: bytes):
        """Returns 409 when a user with the same email already exists."""
        payload = {"name": "Dupe User", "email": "dupe@prima.it"}
        test_client.post(
            "/user",
            data=payload,
            files={"avatar": ("a.png", io.BytesIO(sample_avatar), "image/png")},
        )
        response = test_client.post(
            "/user",
            data=payload,
            files={"avatar": ("b.png", io.BytesIO(sample_avatar), "image/png")},
        )
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_create_user_s3_error(self, test_client: TestClient, sample_avatar: bytes):
        """Returns 500 when S3 upload fails."""
        with patch(
            "app.services.s3_service.S3Service.upload_avatar",
            side_effect=RuntimeError("Storage error: ServiceUnavailable"),
        ):
            response = test_client.post(
                "/user",
                data={"name": "S3 Fail", "email": "s3fail@prima.it"},
                files={"avatar": ("a.png", io.BytesIO(sample_avatar), "image/png")},
            )
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR


class TestHealthEndpoints:
    """Tests for /health and /ready."""

    def test_health(self, test_client: TestClient):
        response = test_client.get("/health")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"status": "healthy"}

    def test_ready(self, test_client: TestClient):
        response = test_client.get("/ready")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"status": "ready"}
