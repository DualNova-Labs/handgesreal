"""
Authentication Pydantic Schemas
Request and response validation schemas for authentication endpoints
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    """Schema for login request"""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=1, description="User password")
    remember_me: bool = Field(default=False, description="Extended session")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"email": "user@example.com", "password": "password123"}
        }
    )


class SignupRequest(BaseModel):
    """Schema for user registration request"""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(
        ..., min_length=6, max_length=128, description="User password"
    )
    name: str = Field(
        ..., min_length=2, max_length=100, description="User display name"
    )
    role: str = Field(default="User", description="User role")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "password": "password123",
                "name": "John Doe",
                "role": "User",
            }
        }
    )


class Token(BaseModel):
    """Schema for JWT token response"""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: Optional[str] = Field(None, description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration time in seconds")

    model_config = ConfigDict(from_attributes=True)


class TokenData(BaseModel):
    """Schema for decoded token data"""

    user_id: Optional[int] = Field(None, description="User ID from token")
    email: Optional[str] = Field(None, description="User email from token")
    role: Optional[str] = Field(None, description="User role from token")
    token_type: Optional[str] = Field(None, description="Token type (access/refresh)")
    exp: Optional[int] = Field(None, description="Token expiration timestamp")
    iat: Optional[int] = Field(None, description="Token issued at timestamp")

    model_config = ConfigDict(from_attributes=True)


class RefreshTokenRequest(BaseModel):
    """Schema for token refresh request"""

    refresh_token: str = Field(..., description="JWT refresh token")

    model_config = ConfigDict(
        json_schema_extra={"example": {"refresh_token": "eyJhbGciOiJIUzI1NiIs..."}}
    )


class PasswordResetRequest(BaseModel):
    """Schema for password reset request"""

    email: EmailStr = Field(..., description="User email address")

    model_config = ConfigDict(
        json_schema_extra={"example": {"email": "user@example.com"}}
    )


class PasswordResetConfirm(BaseModel):
    """Schema for password reset confirmation"""

    token: str = Field(..., description="Password reset token")
    new_password: str = Field(
        ..., min_length=6, max_length=128, description="New password"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"token": "reset_token_here", "new_password": "newpassword123"}
        }
    )


class AuthResponse(BaseModel):
    """Schema for authentication response with user data"""

    success: bool = Field(..., description="Authentication success status")
    message: str = Field(..., description="Response message")
    token: Optional[Token] = Field(None, description="JWT tokens")
    user: Optional[dict] = Field(None, description="User data")

    model_config = ConfigDict(from_attributes=True)


class LogoutResponse(BaseModel):
    """Schema for logout response"""

    success: bool = Field(default=True, description="Logout success status")
    message: str = Field(
        default="Successfully logged out", description="Response message"
    )

    model_config = ConfigDict(from_attributes=True)


class VerifyEmailRequest(BaseModel):
    """Schema for email verification request"""

    token: str = Field(..., description="Email verification token")

    model_config = ConfigDict(
        json_schema_extra={"example": {"token": "verification_token_here"}}
    )


class VerifyEmailResponse(BaseModel):
    """Schema for email verification response"""

    success: bool = Field(..., description="Verification success status")
    message: str = Field(..., description="Response message")

    model_config = ConfigDict(from_attributes=True)
