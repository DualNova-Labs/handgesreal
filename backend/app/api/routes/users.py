"""
Users API Routes
Handles user management operations including profile, preferences, and admin functions
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import (
    get_current_admin_user,
    get_current_user,
    get_password_hash,
    verify_password,
)
from app.models.translation import Translation, TranslationSession
from app.models.user import User
from app.schemas.user import (
    UserCreate,
    UserListResponse,
    UserPasswordUpdate,
    UserPreferences,
    UserProfileResponse,
    UserResponse,
    UserUpdate,
)

router = APIRouter()


@router.get("/me", response_model=UserProfileResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get current user's detailed profile with statistics
    """
    # Get translation statistics
    translation_count = await db.execute(
        select(func.count(Translation.id)).where(Translation.user_id == current_user.id)
    )
    total_translations = translation_count.scalar() or 0

    # Get session count
    session_count = await db.execute(
        select(func.count(TranslationSession.id)).where(
            TranslationSession.user_id == current_user.id
        )
    )
    total_sessions = session_count.scalar() or 0

    # Get average confidence
    avg_confidence_result = await db.execute(
        select(func.avg(Translation.confidence)).where(
            Translation.user_id == current_user.id
        )
    )
    avg_confidence = avg_confidence_result.scalar() or 0.0

    # Get most used gesture
    most_used_result = await db.execute(
        select(Translation.original_gesture, func.count(Translation.id).label("count"))
        .where(Translation.user_id == current_user.id)
        .group_by(Translation.original_gesture)
        .order_by(func.count(Translation.id).desc())
        .limit(1)
    )
    most_used_row = most_used_result.first()
    most_used_gesture = most_used_row[0] if most_used_row else None

    # Calculate member since days
    member_since_days = (datetime.utcnow() - current_user.created_at).days

    return UserProfileResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        role=current_user.role,
        avatar=current_user.avatar,
        bio=current_user.bio,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        preferences=current_user.preferences,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
        last_login=current_user.last_login,
        total_translations=total_translations,
        total_sessions=total_sessions,
        avg_confidence=round(avg_confidence, 2),
        most_used_gesture=most_used_gesture,
        member_since_days=member_since_days,
    )


@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update current user's profile information
    """
    # Update allowed fields
    if user_update.name is not None:
        current_user.name = user_update.name

    if user_update.bio is not None:
        current_user.bio = user_update.bio

    if user_update.avatar is not None:
        current_user.avatar = user_update.avatar

    if user_update.preferences is not None:
        # Merge with existing preferences
        existing_prefs = current_user.preferences or {}
        existing_prefs.update(user_update.preferences.model_dump())
        current_user.preferences = existing_prefs

    current_user.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(current_user)

    return UserResponse.from_orm_model(current_user)


@router.put("/me/password")
async def update_current_user_password(
    password_update: UserPasswordUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update current user's password
    """
    # Verify current password
    if not verify_password(
        password_update.current_password, current_user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    # Update password
    current_user.hashed_password = get_password_hash(password_update.new_password)
    current_user.updated_at = datetime.utcnow()

    await db.commit()

    return {"success": True, "message": "Password updated successfully"}


@router.put("/me/preferences", response_model=UserResponse)
async def update_user_preferences(
    preferences: UserPreferences,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update current user's preferences
    """
    # Merge with existing preferences
    existing_prefs = current_user.preferences or {}
    existing_prefs.update(preferences.model_dump())
    current_user.preferences = existing_prefs
    current_user.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(current_user)

    return UserResponse.from_orm_model(current_user)


@router.delete("/me")
async def delete_current_user_account(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete current user's account
    This is a soft delete - sets is_active to False
    """
    current_user.is_active = False
    current_user.updated_at = datetime.utcnow()

    await db.commit()

    return {"success": True, "message": "Account deactivated successfully"}


# Admin routes


@router.get("/", response_model=UserListResponse)
async def list_users(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(default=None, description="Search query"),
    role: Optional[str] = Query(default=None, description="Filter by role"),
    is_active: Optional[bool] = Query(
        default=None, description="Filter by active status"
    ),
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List all users (Admin only)
    """
    # Build query
    query = select(User)

    # Apply filters
    if search:
        query = query.where(
            (User.name.ilike(f"%{search}%")) | (User.email.ilike(f"%{search}%"))
        )

    if role:
        query = query.where(User.role == role)

    if is_active is not None:
        query = query.where(User.is_active == is_active)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size).order_by(User.created_at.desc())

    # Execute query
    result = await db.execute(query)
    users = result.scalars().all()

    # Calculate total pages
    total_pages = (total + page_size - 1) // page_size

    return UserListResponse(
        users=[UserResponse.from_orm_model(user) for user in users],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get user by ID (Admin only)
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse.from_orm_model(user)


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_create: UserCreate,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new user (Admin only)
    """
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == user_create.email))
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Create new user
    new_user = User(
        email=user_create.email,
        hashed_password=get_password_hash(user_create.password),
        name=user_create.name,
        role=user_create.role,
        bio=user_create.bio,
        is_active=True,
        is_verified=True,  # Admin-created users are auto-verified
        preferences=user_create.preferences.model_dump()
        if user_create.preferences
        else {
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

    return UserResponse.from_orm_model(new_user)


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update user by ID (Admin only)
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Update fields
    if user_update.name is not None:
        user.name = user_update.name

    if user_update.bio is not None:
        user.bio = user_update.bio

    if user_update.avatar is not None:
        user.avatar = user_update.avatar

    if user_update.role is not None:
        user.role = user_update.role

    if user_update.preferences is not None:
        existing_prefs = user.preferences or {}
        existing_prefs.update(user_update.preferences.model_dump())
        user.preferences = existing_prefs

    user.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(user)

    return UserResponse.from_orm_model(user)


@router.delete("/{user_id}")
async def delete_user(
    user_id: int,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete user by ID (Admin only)
    This is a soft delete - sets is_active to False
    """
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user.is_active = False
    user.updated_at = datetime.utcnow()

    await db.commit()

    return {"success": True, "message": "User deactivated successfully"}


@router.post("/{user_id}/activate")
async def activate_user(
    user_id: int,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Activate a deactivated user (Admin only)
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user.is_active = True
    user.updated_at = datetime.utcnow()

    await db.commit()

    return {"success": True, "message": "User activated successfully"}


@router.post("/{user_id}/reset-password")
async def reset_user_password(
    user_id: int,
    new_password: str,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Reset user's password (Admin only)
    """
    if len(new_password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user.hashed_password = get_password_hash(new_password)
    user.updated_at = datetime.utcnow()

    await db.commit()

    return {"success": True, "message": "Password reset successfully"}
