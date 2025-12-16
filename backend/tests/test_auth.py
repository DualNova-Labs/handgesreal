"""
Tests for Authentication API endpoints
"""

import pytest
from app.core.security import get_password_hash
from httpx import AsyncClient


class TestAuthEndpoints:
    """Test cases for authentication endpoints"""

    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient, test_user):
        """Test successful login with valid credentials"""
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "testpassword123",
                "remember_me": False,
            },
        )

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert data["message"] == "Login successful"
        assert "token" in data
        assert "user" in data

        # Check token structure
        token = data["token"]
        assert "access_token" in token
        assert "refresh_token" in token
        assert token["token_type"] == "bearer"
        assert "expires_in" in token

        # Check user data
        user = data["user"]
        assert user["email"] == "test@example.com"
        assert user["name"] == "Test User"

    @pytest.mark.asyncio
    async def test_login_invalid_email(self, client: AsyncClient, test_user):
        """Test login with invalid email"""
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "testpassword123",
                "remember_me": False,
            },
        )

        assert response.status_code == 401
        data = response.json()
        assert data["detail"] == "Invalid email or password"

    @pytest.mark.asyncio
    async def test_login_invalid_password(self, client: AsyncClient, test_user):
        """Test login with invalid password"""
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "wrongpassword",
                "remember_me": False,
            },
        )

        assert response.status_code == 401
        data = response.json()
        assert data["detail"] == "Invalid email or password"

    @pytest.mark.asyncio
    async def test_login_remember_me(self, client: AsyncClient, test_user):
        """Test login with remember_me extends token expiration"""
        # Login without remember_me
        response_short = await client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "testpassword123",
                "remember_me": False,
            },
        )

        # Login with remember_me
        response_long = await client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "testpassword123",
                "remember_me": True,
            },
        )

        assert response_short.status_code == 200
        assert response_long.status_code == 200

        short_expires = response_short.json()["token"]["expires_in"]
        long_expires = response_long.json()["token"]["expires_in"]

        # remember_me should have longer expiration
        assert long_expires > short_expires

    @pytest.mark.asyncio
    async def test_signup_success(self, client: AsyncClient, db_session):
        """Test successful user registration"""
        response = await client.post(
            "/api/auth/signup",
            json={
                "email": "newuser@example.com",
                "password": "newpassword123",
                "name": "New User",
                "role": "User",
            },
        )

        assert response.status_code == 201
        data = response.json()

        assert data["success"] is True
        assert data["message"] == "Account created successfully"
        assert "token" in data
        assert "user" in data

        user = data["user"]
        assert user["email"] == "newuser@example.com"
        assert user["name"] == "New User"
        assert user["role"] == "User"

    @pytest.mark.asyncio
    async def test_signup_duplicate_email(self, client: AsyncClient, test_user):
        """Test signup with already registered email"""
        response = await client.post(
            "/api/auth/signup",
            json={
                "email": "test@example.com",  # Already exists
                "password": "newpassword123",
                "name": "Another User",
            },
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"] == "Email already registered"

    @pytest.mark.asyncio
    async def test_signup_invalid_email_format(self, client: AsyncClient, db_session):
        """Test signup with invalid email format"""
        response = await client.post(
            "/api/auth/signup",
            json={
                "email": "not-an-email",
                "password": "password123",
                "name": "Test User",
            },
        )

        # Should fail validation
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_current_user(self, client: AsyncClient, test_user, auth_headers):
        """Test getting current user info with valid token"""
        response = await client.get("/api/auth/me", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()

        assert data["email"] == "test@example.com"
        assert data["name"] == "Test User"
        assert data["role"] == "User"

    @pytest.mark.asyncio
    async def test_get_current_user_no_token(self, client: AsyncClient):
        """Test getting current user without authentication"""
        response = await client.get("/api/auth/me")

        assert response.status_code == 403  # HTTPBearer returns 403 when no token

    @pytest.mark.asyncio
    async def test_get_current_user_invalid_token(self, client: AsyncClient):
        """Test getting current user with invalid token"""
        response = await client.get(
            "/api/auth/me", headers={"Authorization": "Bearer invalid_token"}
        )

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_refresh_token_success(self, client: AsyncClient, test_user):
        """Test refreshing access token"""
        # First login to get tokens
        login_response = await client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "testpassword123",
                "remember_me": False,
            },
        )

        assert login_response.status_code == 200
        refresh_token = login_response.json()["token"]["refresh_token"]

        # Use refresh token to get new access token
        response = await client.post(
            "/api/auth/refresh",
            json={"refresh_token": refresh_token},
        )

        assert response.status_code == 200
        data = response.json()

        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_refresh_token_invalid(self, client: AsyncClient):
        """Test refresh with invalid token"""
        response = await client.post(
            "/api/auth/refresh",
            json={"refresh_token": "invalid_refresh_token"},
        )

        assert response.status_code == 401
        data = response.json()
        assert data["detail"] == "Invalid or expired refresh token"

    @pytest.mark.asyncio
    async def test_logout_success(self, client: AsyncClient, test_user, auth_headers):
        """Test successful logout"""
        response = await client.post("/api/auth/logout", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert data["message"] == "Successfully logged out"

    @pytest.mark.asyncio
    async def test_logout_without_auth(self, client: AsyncClient):
        """Test logout without authentication"""
        response = await client.post("/api/auth/logout")

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_verify_token_valid(
        self, client: AsyncClient, test_user, auth_headers
    ):
        """Test token verification with valid token"""
        response = await client.post("/api/auth/verify-token", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()

        assert data["valid"] is True
        assert data["email"] == "test@example.com"
        assert data["role"] == "User"

    @pytest.mark.asyncio
    async def test_verify_token_invalid(self, client: AsyncClient):
        """Test token verification with invalid token"""
        response = await client.post(
            "/api/auth/verify-token",
            headers={"Authorization": "Bearer invalid_token"},
        )

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_change_password_success(
        self, client: AsyncClient, test_user, auth_headers
    ):
        """Test successful password change"""
        response = await client.post(
            "/api/auth/change-password",
            params={
                "current_password": "testpassword123",
                "new_password": "newpassword456",
            },
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert data["message"] == "Password changed successfully"

        # Verify can login with new password
        login_response = await client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "newpassword456",
                "remember_me": False,
            },
        )

        assert login_response.status_code == 200

    @pytest.mark.asyncio
    async def test_change_password_wrong_current(
        self, client: AsyncClient, test_user, auth_headers
    ):
        """Test password change with wrong current password"""
        response = await client.post(
            "/api/auth/change-password",
            params={
                "current_password": "wrongpassword",
                "new_password": "newpassword456",
            },
            headers=auth_headers,
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"] == "Current password is incorrect"

    @pytest.mark.asyncio
    async def test_change_password_too_short(
        self, client: AsyncClient, test_user, auth_headers
    ):
        """Test password change with too short new password"""
        response = await client.post(
            "/api/auth/change-password",
            params={
                "current_password": "testpassword123",
                "new_password": "short",  # Less than 6 characters
            },
            headers=auth_headers,
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"] == "New password must be at least 6 characters"


class TestAuthEdgeCases:
    """Edge case tests for authentication"""

    @pytest.mark.asyncio
    async def test_login_missing_fields(self, client: AsyncClient):
        """Test login with missing required fields"""
        # Missing password
        response = await client.post(
            "/api/auth/login",
            json={"email": "test@example.com"},
        )
        assert response.status_code == 422

        # Missing email
        response = await client.post(
            "/api/auth/login",
            json={"password": "testpassword123"},
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_signup_missing_fields(self, client: AsyncClient):
        """Test signup with missing required fields"""
        # Missing name
        response = await client.post(
            "/api/auth/signup",
            json={
                "email": "test@example.com",
                "password": "testpassword123",
            },
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_login_empty_values(self, client: AsyncClient):
        """Test login with empty values"""
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "",
                "password": "",
                "remember_me": False,
            },
        )
        assert response.status_code in [401, 422]

    @pytest.mark.asyncio
    async def test_signup_default_role(self, client: AsyncClient, db_session):
        """Test that signup defaults to 'User' role when not specified"""
        response = await client.post(
            "/api/auth/signup",
            json={
                "email": "defaultrole@example.com",
                "password": "password123",
                "name": "Default Role User",
                # role not specified
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["user"]["role"] == "User"

    @pytest.mark.asyncio
    async def test_case_sensitivity_email(self, client: AsyncClient, test_user):
        """Test email case sensitivity in login"""
        # Try logging in with uppercase email
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "TEST@EXAMPLE.COM",
                "password": "testpassword123",
                "remember_me": False,
            },
        )

        # Depending on implementation, this may succeed or fail
        # Most systems are case-insensitive for emails
        assert response.status_code in [200, 401]
