"""
User Service
Handles user-related business logic operations
"""

from datetime import datetime
from typing import Optional

from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash, verify_password
from app.models.translation import Translation, TranslationSession
from app.models.user import User


class UserService:
    """
    Service for managing user operations

    This service handles:
    - User CRUD operations
    - Profile management
    - User statistics
    - Preferences management
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        Get a user by ID

        Args:
            user_id: User ID

        Returns:
            User: The user object or None
        """
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """
        Get a user by email address

        Args:
            email: User email

        Returns:
            User: The user object or None
        """
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def create_user(
        self,
        email: str,
        password: str,
        name: str,
        role: str = "User",
        **kwargs,
    ) -> User:
        """
        Create a new user

        Args:
            email: User email
            password: Plain text password (will be hashed)
            name: User display name
            role: User role
            **kwargs: Additional user attributes

        Returns:
            User: The created user
        """
        hashed_password = get_password_hash(password)

        user = User(
            email=email,
            hashed_password=hashed_password,
            name=name,
            role=role,
            is_active=True,
            is_verified=False,
            preferences={
                "theme": "light",
                "notifications": True,
                "language": "en",
                "voice_speed": 1.0,
                "voice_type": "default",
            },
            **kwargs,
        )

        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)

        logger.info(f"Created user: {email}")
        return user

    async def update_user(
        self,
        user_id: int,
        **updates,
    ) -> Optional[User]:
        """
        Update a user

        Args:
            user_id: User ID to update
            **updates: Fields to update

        Returns:
            User: Updated user or None if not found
        """
        user = await self.get_user_by_id(user_id)

        if not user:
            return None

        for field, value in updates.items():
            if hasattr(user, field) and value is not None:
                setattr(user, field, value)

        user.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(user)

        logger.info(f"Updated user: {user.email}")
        return user

    async def update_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str,
    ) -> bool:
        """
        Update user password

        Args:
            user_id: User ID
            current_password: Current password for verification
            new_password: New password

        Returns:
            bool: True if updated successfully
        """
        user = await self.get_user_by_id(user_id)

        if not user:
            return False

        if not verify_password(current_password, user.hashed_password):
            return False

        user.hashed_password = get_password_hash(new_password)
        user.updated_at = datetime.utcnow()

        await self.db.commit()

        logger.info(f"Password updated for user: {user.email}")
        return True

    async def update_preferences(
        self,
        user_id: int,
        preferences: dict,
    ) -> Optional[User]:
        """
        Update user preferences

        Args:
            user_id: User ID
            preferences: Preferences dictionary to merge

        Returns:
            User: Updated user or None
        """
        user = await self.get_user_by_id(user_id)

        if not user:
            return None

        existing_prefs = user.preferences or {}
        existing_prefs.update(preferences)
        user.preferences = existing_prefs
        user.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def deactivate_user(self, user_id: int) -> bool:
        """
        Deactivate a user account

        Args:
            user_id: User ID to deactivate

        Returns:
            bool: True if deactivated
        """
        user = await self.get_user_by_id(user_id)

        if not user:
            return False

        user.is_active = False
        user.updated_at = datetime.utcnow()

        await self.db.commit()

        logger.info(f"Deactivated user: {user.email}")
        return True

    async def activate_user(self, user_id: int) -> bool:
        """
        Activate a user account

        Args:
            user_id: User ID to activate

        Returns:
            bool: True if activated
        """
        user = await self.get_user_by_id(user_id)

        if not user:
            return False

        user.is_active = True
        user.updated_at = datetime.utcnow()

        await self.db.commit()

        logger.info(f"Activated user: {user.email}")
        return True

    async def update_last_login(self, user_id: int) -> None:
        """
        Update user's last login timestamp

        Args:
            user_id: User ID
        """
        user = await self.get_user_by_id(user_id)

        if user:
            user.last_login = datetime.utcnow()
            await self.db.commit()

    async def get_user_stats(self, user_id: int) -> dict:
        """
        Get user statistics

        Args:
            user_id: User ID

        Returns:
            dict: User statistics
        """
        # Total translations
        total_translations_result = await self.db.execute(
            select(func.count(Translation.id)).where(Translation.user_id == user_id)
        )
        total_translations = total_translations_result.scalar() or 0

        # Total sessions
        total_sessions_result = await self.db.execute(
            select(func.count(TranslationSession.id)).where(
                TranslationSession.user_id == user_id
            )
        )
        total_sessions = total_sessions_result.scalar() or 0

        # Average confidence
        avg_confidence_result = await self.db.execute(
            select(func.avg(Translation.confidence)).where(
                Translation.user_id == user_id
            )
        )
        avg_confidence = avg_confidence_result.scalar() or 0.0

        # Most used gesture
        most_used_result = await self.db.execute(
            select(
                Translation.original_gesture, func.count(Translation.id).label("count")
            )
            .where(Translation.user_id == user_id)
            .group_by(Translation.original_gesture)
            .order_by(func.count(Translation.id).desc())
            .limit(1)
        )
        most_used_row = most_used_result.first()
        most_used_gesture = most_used_row[0] if most_used_row else None

        return {
            "total_translations": total_translations,
            "total_sessions": total_sessions,
            "avg_confidence": round(avg_confidence, 2),
            "most_used_gesture": most_used_gesture,
        }

    async def search_users(
        self,
        query: str,
        limit: int = 10,
    ) -> list[User]:
        """
        Search users by name or email

        Args:
            query: Search query
            limit: Maximum results

        Returns:
            list: Matching users
        """
        search_term = f"%{query}%"
        result = await self.db.execute(
            select(User)
            .where((User.name.ilike(search_term)) | (User.email.ilike(search_term)))
            .order_by(User.name)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_all_users(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None,
        role: Optional[str] = None,
    ) -> dict:
        """
        Get paginated list of users

        Args:
            page: Page number
            page_size: Items per page
            is_active: Filter by active status
            role: Filter by role

        Returns:
            dict: Paginated user list
        """
        query = select(User)

        if is_active is not None:
            query = query.where(User.is_active == is_active)

        if role:
            query = query.where(User.role == role)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size).order_by(User.created_at.desc())

        result = await self.db.execute(query)
        users = result.scalars().all()

        return {
            "users": [u.to_dict() for u in users],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }
