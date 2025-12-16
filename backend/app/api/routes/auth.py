"""
Authentication API Routes
Handles user login, signup, token refresh, and logout
"""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_current_user,
    get_password_hash,
    verify_password,
    verify_token,
)
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutResponse,
    RefreshTokenRequest,
    SignupRequest,
    Token,
)
from app.schemas.user import UserResponse

router = APIRouter()


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    """
    Authenticate user and return JWT tokens

    - **email**: User's email address
    - **password**: User's password
    - **remember_me**: If true, extends token expiration
    """
    # Find user by email
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify password
    if not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated",
        )

    # Set token expiration based on remember_me
    if request.remember_me:
        access_token_expires = timedelta(days=7)
        refresh_token_expires = timedelta(days=30)
    else:
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        refresh_token_expires = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    # Create tokens
    token_data = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
    }

    access_token = create_access_token(token_data, access_token_expires)
    refresh_token = create_refresh_token(token_data, refresh_token_expires)

    # Update last login
    user.last_login = datetime.utcnow()
    await db.commit()

    # Calculate expires_in in seconds
    expires_in = int(access_token_expires.total_seconds())

    return AuthResponse(
        success=True,
        message="Login successful",
        token=Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=expires_in,
        ),
        user=user.to_dict(),
    )


@router.post(
    "/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED
)
async def signup(request: SignupRequest, db: AsyncSession = Depends(get_db)):
    """
    Register a new user account

    - **email**: User's email address (must be unique)
    - **password**: User's password (min 6 characters)
    - **name**: User's display name
    - **role**: User role (default: User)
    """
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == request.email))
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Create new user
    hashed_password = get_password_hash(request.password)

    new_user = User(
        email=request.email,
        hashed_password=hashed_password,
        name=request.name,
        role=request.role or "User",
        is_active=True,
        is_verified=False,  # Require email verification in production
        preferences={
            "theme": "light",
            "notifications": True,
            "language": "en",
            "voice_speed": 1.0,
            "voice_type": "default",
        },
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    # Create tokens for automatic login after signup
    token_data = {
        "sub": str(new_user.id),
        "email": new_user.email,
        "role": new_user.role,
    }

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(token_data, access_token_expires)
    refresh_token = create_refresh_token(token_data)

    expires_in = int(access_token_expires.total_seconds())

    return AuthResponse(
        success=True,
        message="Account created successfully",
        token=Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=expires_in,
        ),
        user=new_user.to_dict(),
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    request: RefreshTokenRequest, db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token

    - **refresh_token**: Valid refresh token
    """
    # Verify refresh token
    user_id = verify_token(request.refresh_token, token_type="refresh")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user from database
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated",
        )

    # Create new tokens
    token_data = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
    }

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    new_access_token = create_access_token(token_data, access_token_expires)
    new_refresh_token = create_refresh_token(token_data)

    expires_in = int(access_token_expires.total_seconds())

    return Token(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=expires_in,
    )


@router.post("/logout", response_model=LogoutResponse)
async def logout(current_user: User = Depends(get_current_user)):
    """
    Logout current user

    In a production environment, this would invalidate the token
    by adding it to a blacklist or using token versioning.
    """
    # In a stateless JWT setup, we just return success
    # Client should remove the token from storage
    # For enhanced security, implement token blacklisting

    return LogoutResponse(
        success=True,
        message="Successfully logged out",
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get current authenticated user information
    """
    return UserResponse.from_orm_model(current_user)


@router.post("/verify-token")
async def verify_access_token(
    current_user: User = Depends(get_current_user),
):
    """
    Verify if the current access token is valid

    Returns user info if token is valid
    """
    return {
        "valid": True,
        "user_id": current_user.id,
        "email": current_user.email,
        "role": current_user.role,
    }


@router.post("/change-password")
async def change_password(
    current_password: str,
    new_password: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Change user password

    - **current_password**: User's current password
    - **new_password**: New password (min 6 characters)
    """
    # Verify current password
    if not verify_password(current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    # Validate new password
    if len(new_password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 6 characters",
        )

    # Update password
    current_user.hashed_password = get_password_hash(new_password)
    await db.commit()

    return {"success": True, "message": "Password changed successfully"}
