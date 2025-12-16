"""
Gesture Service
Handles gesture library operations and gesture data management
"""

from datetime import datetime
from typing import Optional

from loguru import logger
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.gesture import Gesture, GestureCategory


class GestureService:
    """
    Service for managing gesture library operations

    This service handles:
    - CRUD operations for gestures
    - Category management
    - Gesture search and filtering
    - Statistics and analytics
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all_gestures(
        self,
        page: int = 1,
        page_size: int = 20,
        category_id: Optional[int] = None,
        difficulty: Optional[str] = None,
        search: Optional[str] = None,
    ) -> dict:
        """
        Get paginated list of gestures with optional filtering

        Args:
            page: Page number (1-indexed)
            page_size: Number of items per page
            category_id: Filter by category ID
            difficulty: Filter by difficulty level
            search: Search query for name/description

        Returns:
            dict: Paginated gesture list with metadata
        """
        query = select(Gesture).options(selectinload(Gesture.category))

        # Apply filters
        if category_id:
            query = query.where(Gesture.category_id == category_id)

        if difficulty:
            query = query.where(Gesture.difficulty == difficulty)

        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Gesture.name.ilike(search_term),
                    Gesture.description.ilike(search_term),
                )
            )

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size).order_by(Gesture.name)

        result = await self.db.execute(query)
        gestures = result.scalars().all()

        return {
            "gestures": [g.to_dict() for g in gestures],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }

    async def get_gesture_by_id(self, gesture_id: int) -> Optional[Gesture]:
        """
        Get a single gesture by ID

        Args:
            gesture_id: Gesture ID

        Returns:
            Gesture: The gesture object or None
        """
        result = await self.db.execute(
            select(Gesture)
            .options(selectinload(Gesture.category))
            .where(Gesture.id == gesture_id)
        )
        return result.scalar_one_or_none()

    async def get_gesture_by_name(self, name: str) -> Optional[Gesture]:
        """
        Get a gesture by name

        Args:
            name: Gesture name

        Returns:
            Gesture: The gesture object or None
        """
        result = await self.db.execute(
            select(Gesture)
            .options(selectinload(Gesture.category))
            .where(Gesture.name == name)
        )
        return result.scalar_one_or_none()

    async def create_gesture(
        self,
        name: str,
        category_id: int,
        description: Optional[str] = None,
        difficulty: str = "Medium",
        usage_frequency: str = "Medium",
        **kwargs,
    ) -> Gesture:
        """
        Create a new gesture

        Args:
            name: Gesture name
            category_id: Category ID
            description: Gesture description
            difficulty: Difficulty level
            usage_frequency: Usage frequency
            **kwargs: Additional gesture attributes

        Returns:
            Gesture: The created gesture
        """
        gesture = Gesture(
            name=name,
            category_id=category_id,
            description=description,
            difficulty=difficulty,
            usage_frequency=usage_frequency,
            **kwargs,
        )

        self.db.add(gesture)
        await self.db.commit()
        await self.db.refresh(gesture)

        logger.info(f"Created gesture: {name}")
        return gesture

    async def update_gesture(
        self,
        gesture_id: int,
        **updates,
    ) -> Optional[Gesture]:
        """
        Update a gesture

        Args:
            gesture_id: Gesture ID to update
            **updates: Fields to update

        Returns:
            Gesture: Updated gesture or None if not found
        """
        gesture = await self.get_gesture_by_id(gesture_id)

        if not gesture:
            return None

        for field, value in updates.items():
            if hasattr(gesture, field) and value is not None:
                setattr(gesture, field, value)

        gesture.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(gesture)

        logger.info(f"Updated gesture: {gesture.name}")
        return gesture

    async def delete_gesture(self, gesture_id: int) -> bool:
        """
        Delete a gesture

        Args:
            gesture_id: Gesture ID to delete

        Returns:
            bool: True if deleted, False if not found
        """
        gesture = await self.get_gesture_by_id(gesture_id)

        if not gesture:
            return False

        await self.db.delete(gesture)
        await self.db.commit()

        logger.info(f"Deleted gesture: {gesture.name}")
        return True

    async def get_all_categories(self) -> list[GestureCategory]:
        """
        Get all gesture categories

        Returns:
            list: List of all categories
        """
        result = await self.db.execute(
            select(GestureCategory)
            .options(selectinload(GestureCategory.gestures))
            .order_by(GestureCategory.name)
        )
        return list(result.scalars().all())

    async def get_category_by_id(self, category_id: int) -> Optional[GestureCategory]:
        """
        Get a category by ID

        Args:
            category_id: Category ID

        Returns:
            GestureCategory: The category or None
        """
        result = await self.db.execute(
            select(GestureCategory)
            .options(selectinload(GestureCategory.gestures))
            .where(GestureCategory.id == category_id)
        )
        return result.scalar_one_or_none()

    async def create_category(
        self,
        name: str,
        description: Optional[str] = None,
        icon: Optional[str] = None,
    ) -> GestureCategory:
        """
        Create a new gesture category

        Args:
            name: Category name
            description: Category description
            icon: Category icon/emoji

        Returns:
            GestureCategory: The created category
        """
        category = GestureCategory(
            name=name,
            description=description,
            icon=icon,
        )

        self.db.add(category)
        await self.db.commit()
        await self.db.refresh(category)

        logger.info(f"Created category: {name}")
        return category

    async def get_gesture_stats(self) -> dict:
        """
        Get gesture library statistics

        Returns:
            dict: Statistics about the gesture library
        """
        # Total gestures
        total_gestures_result = await self.db.execute(select(func.count(Gesture.id)))
        total_gestures = total_gestures_result.scalar() or 0

        # Total categories
        total_categories_result = await self.db.execute(
            select(func.count(GestureCategory.id))
        )
        total_categories = total_categories_result.scalar() or 0

        # Average accuracy
        avg_accuracy_result = await self.db.execute(
            select(func.avg(Gesture.model_accuracy))
        )
        avg_accuracy = avg_accuracy_result.scalar() or 0.0

        # Most recognized
        most_recognized_result = await self.db.execute(
            select(Gesture.name).order_by(Gesture.recognition_count.desc()).limit(1)
        )
        most_recognized = most_recognized_result.scalar()

        # Gestures by difficulty
        difficulty_result = await self.db.execute(
            select(Gesture.difficulty, func.count(Gesture.id)).group_by(
                Gesture.difficulty
            )
        )
        by_difficulty = {row[0]: row[1] for row in difficulty_result.all()}

        return {
            "total_gestures": total_gestures,
            "total_categories": total_categories,
            "avg_accuracy": round(avg_accuracy, 2),
            "most_recognized": most_recognized,
            "by_difficulty": by_difficulty,
        }

    async def increment_recognition_count(self, gesture_id: int) -> bool:
        """
        Increment the recognition count for a gesture

        Args:
            gesture_id: Gesture ID

        Returns:
            bool: True if successful
        """
        gesture = await self.get_gesture_by_id(gesture_id)

        if not gesture:
            return False

        gesture.recognition_count += 1
        await self.db.commit()

        return True

    async def search_gestures(
        self,
        query: str,
        limit: int = 10,
    ) -> list[Gesture]:
        """
        Search gestures by name or description

        Args:
            query: Search query
            limit: Maximum results to return

        Returns:
            list: Matching gestures
        """
        search_term = f"%{query}%"
        result = await self.db.execute(
            select(Gesture)
            .options(selectinload(Gesture.category))
            .where(
                or_(
                    Gesture.name.ilike(search_term),
                    Gesture.description.ilike(search_term),
                )
            )
            .order_by(Gesture.name)
            .limit(limit)
        )
        return list(result.scalars().all())
