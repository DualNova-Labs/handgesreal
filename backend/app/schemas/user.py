"""
User Pydantic Schemas
Request and response validation schemas for user-related endpoints
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserPreferences(BaseModel):
    """User preferences schema"""

    theme: str = Field(default="light", description="UI theme preference")
    notifications: bool = Field(default=True, description="Enable notifications")
    language: str = Field(default="en", description="Preferred language")
    voice_speed: float = Field(
        default=1.0, ge=0.5, le=2.0, description="TTS voice speed"
    )
    voice_type: str = Field(default="default", description="TTS voice type")

    model_config = ConfigDict(from_attributes=True)


class UserBase(BaseModel):
    """Base user schema with common fields"""

    email: EmailStr = Field(..., description="User email address")
    name: str = Field(
        ..., min_length=2, max_length=100, description="User display name"
    )
    role: str = Field(default="User", description="User role")


class UserCreate(UserBase):
    """Schema for creating a new user"""

    password: str = Field(
        ..., min_length=6, max_length=128, description="User password"
    )
    bio: Optional[str] = Field(None, max_length=500, description="User bio")
    preferences: Optional[UserPreferences] = Field(
        default=None, description="User preferences"
    )


class UserUpdate(BaseModel):
    """Schema for updating user profile"""

    name: Optional[str] = Field(
        None, min_length=2, max_length=100, description="User display name"
    )
    bio: Optional[str] = Field(None, max_length=500, description="User bio")
    avatar: Optional[str] = Field(None, max_length=500, description="Avatar URL")
    role: Optional[str] = Field(None, description="User role")
    preferences: Optional[UserPreferences] = Field(None, description="User preferences")


class UserPasswordUpdate(BaseModel):
    """Schema for updating user password"""

    current_password: str = Field(..., description="Current password")
    new_password: str = Field(
        ..., min_length=6, max_length=128, description="New password"
    )


class UserResponse(BaseModel):
    """Schema for user response data"""

    id: int = Field(..., description="User ID")
    email: EmailStr = Field(..., description="User email address")
    name: str = Field(..., description="User display name")
    role: str = Field(..., description="User role")
    avatar: Optional[str] = Field(None, description="Avatar URL")
    bio: Optional[str] = Field(None, description="User bio")
    is_active: bool = Field(..., description="Account active status")
    is_verified: bool = Field(..., description="Email verification status")
    preferences: Optional[dict] = Field(None, description="User preferences")
    created_at: datetime = Field(..., description="Account creation date")
    updated_at: datetime = Field(..., description="Last update date")
    last_login: Optional[datetime] = Field(None, description="Last login date")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_model(cls, user) -> "UserResponse":
        """Create response from ORM model"""
        return cls(
            id=user.id,
            email=user.email,
            name=user.name,
            role=user.role,
            avatar=user.avatar,
            bio=user.bio,
            is_active=user.is_active,
            is_verified=user.is_verified,
            preferences=user.preferences,
            created_at=user.created_at,
            updated_at=user.updated_at,
            last_login=user.last_login,
        )


class UserListResponse(BaseModel):
    """Schema for paginated user list response"""

    users: list[UserResponse] = Field(..., description="List of users")
    total: int = Field(..., description="Total number of users")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")

    model_config = ConfigDict(from_attributes=True)


class UserProfileResponse(UserResponse):
    """Extended user profile response with statistics"""

    total_translations: int = Field(default=0, description="Total translations made")
    total_sessions: int = Field(default=0, description="Total recognition sessions")
    avg_confidence: float = Field(
        default=0.0, description="Average recognition confidence"
    )
    most_used_gesture: Optional[str] = Field(
        None, description="Most frequently used gesture"
    )
    member_since_days: int = Field(default=0, description="Days since account creation")

    model_config = ConfigDict(from_attributes=True)
