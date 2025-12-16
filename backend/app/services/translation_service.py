"""
Translation Service
Handles translation history operations, session management, and export functionality
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from loguru import logger
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.gesture import Gesture
from app.models.translation import Translation, TranslationSession


class TranslationService:
    """
    Service for managing translation operations

    This service handles:
    - Translation CRUD operations
    - Session management
    - Translation history and statistics
    - Export functionality
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # Translation Operations

    async def create_translation(
        self,
        user_id: int,
        original_gesture: str,
        translated_text: str,
        confidence: float,
        session_id: Optional[int] = None,
        gesture_id: Optional[int] = None,
        duration: float = 0.0,
        audio_generated: bool = False,
        audio_url: Optional[str] = None,
        frame_count: int = 1,
        hand_landmarks: Optional[str] = None,
    ) -> Translation:
        """
        Create a new translation record

        Args:
            user_id: User ID who made the translation
            original_gesture: Detected gesture name
            translated_text: Translated text output
            confidence: Recognition confidence (0-100)
            session_id: Optional session ID
            gesture_id: Optional gesture ID
            duration: Recognition duration in seconds
            audio_generated: Whether audio was generated
            audio_url: URL to audio file
            frame_count: Number of frames processed
            hand_landmarks: JSON string of landmarks

        Returns:
            Translation: The created translation record
        """
        translation = Translation(
            user_id=user_id,
            session_id=session_id,
            gesture_id=gesture_id,
            original_gesture=original_gesture,
            translated_text=translated_text,
            confidence=confidence,
            duration=duration,
            audio_generated=audio_generated,
            audio_url=audio_url,
            frame_count=frame_count,
            hand_landmarks=hand_landmarks,
        )

        self.db.add(translation)

        # Update gesture recognition count if gesture_id provided
        if gesture_id:
            gesture_result = await self.db.execute(
                select(Gesture).where(Gesture.id == gesture_id)
            )
            gesture = gesture_result.scalar_one_or_none()
            if gesture:
                gesture.recognition_count += 1

        # Update session statistics if session_id provided
        if session_id:
            await self._update_session_stats(session_id)

        await self.db.commit()
        await self.db.refresh(translation)

        logger.debug(f"Created translation {translation.id}: {original_gesture}")
        return translation

    async def get_translation_by_id(
        self,
        translation_id: int,
        user_id: Optional[int] = None,
    ) -> Optional[Translation]:
        """
        Get a translation by ID

        Args:
            translation_id: Translation ID
            user_id: Optional user ID for access verification

        Returns:
            Translation: The translation or None
        """
        query = select(Translation).where(Translation.id == translation_id)

        if user_id:
            query = query.where(Translation.user_id == user_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_user_translations(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        session_id: Optional[int] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        min_confidence: Optional[float] = None,
        sort_by: str = "timestamp",
        sort_order: str = "desc",
    ) -> Dict[str, Any]:
        """
        Get paginated translations for a user

        Args:
            user_id: User ID
            page: Page number
            page_size: Items per page
            search: Search query
            session_id: Filter by session
            date_from: Filter from date
            date_to: Filter to date
            min_confidence: Minimum confidence threshold
            sort_by: Sort field
            sort_order: Sort direction

        Returns:
            dict: Paginated translation list
        """
        query = select(Translation).where(Translation.user_id == user_id)

        # Apply filters
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Translation.original_gesture.ilike(search_term),
                    Translation.translated_text.ilike(search_term),
                )
            )

        if session_id:
            query = query.where(Translation.session_id == session_id)

        if date_from:
            query = query.where(Translation.timestamp >= date_from)

        if date_to:
            query = query.where(Translation.timestamp <= date_to)

        if min_confidence is not None:
            query = query.where(Translation.confidence >= min_confidence)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        # Apply sorting
        sort_column = getattr(Translation, sort_by, Translation.timestamp)
        if sort_order.lower() == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        result = await self.db.execute(query)
        translations = result.scalars().all()

        return {
            "translations": [t.to_dict() for t in translations],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }

    async def get_recent_translations(
        self,
        user_id: int,
        limit: int = 50,
        filter_type: Optional[str] = None,
    ) -> List[Translation]:
        """
        Get recent translations for a user

        Args:
            user_id: User ID
            limit: Maximum number of translations
            filter_type: Time-based filter (Today, Yesterday, This Week, etc.)

        Returns:
            list: List of recent translations
        """
        query = select(Translation).where(Translation.user_id == user_id)

        # Apply time-based filters
        now = datetime.utcnow()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        if filter_type == "Today":
            query = query.where(Translation.timestamp >= today_start)
        elif filter_type == "Yesterday":
            yesterday_start = today_start - timedelta(days=1)
            query = query.where(
                and_(
                    Translation.timestamp >= yesterday_start,
                    Translation.timestamp < today_start,
                )
            )
        elif filter_type == "This Week":
            week_start = today_start - timedelta(days=7)
            query = query.where(Translation.timestamp >= week_start)
        elif filter_type == "High Confidence":
            query = query.where(Translation.confidence >= 90)
        elif filter_type == "Low Confidence":
            query = query.where(Translation.confidence < 90)

        query = query.order_by(Translation.timestamp.desc()).limit(limit)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def delete_translation(
        self,
        translation_id: int,
        user_id: int,
    ) -> bool:
        """
        Delete a translation

        Args:
            translation_id: Translation ID
            user_id: User ID for verification

        Returns:
            bool: True if deleted successfully
        """
        translation = await self.get_translation_by_id(translation_id, user_id)

        if not translation:
            return False

        await self.db.delete(translation)
        await self.db.commit()

        logger.info(f"Deleted translation {translation_id}")
        return True

    async def delete_multiple_translations(
        self,
        translation_ids: List[int],
        user_id: int,
    ) -> int:
        """
        Delete multiple translations

        Args:
            translation_ids: List of translation IDs
            user_id: User ID for verification

        Returns:
            int: Number of translations deleted
        """
        result = await self.db.execute(
            select(Translation).where(
                and_(
                    Translation.id.in_(translation_ids),
                    Translation.user_id == user_id,
                )
            )
        )
        translations = result.scalars().all()

        deleted_count = 0
        for translation in translations:
            await self.db.delete(translation)
            deleted_count += 1

        await self.db.commit()

        logger.info(f"Deleted {deleted_count} translations for user {user_id}")
        return deleted_count

    # Session Operations

    async def create_session(
        self,
        user_id: int,
        session_name: Optional[str] = None,
    ) -> TranslationSession:
        """
        Create a new translation session

        Args:
            user_id: User ID
            session_name: Optional session name

        Returns:
            TranslationSession: The created session
        """
        session = TranslationSession(
            user_id=user_id,
            session_name=session_name,
            is_active=True,
        )

        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)

        logger.info(f"Created translation session {session.id} for user {user_id}")
        return session

    async def get_session_by_id(
        self,
        session_id: int,
        user_id: Optional[int] = None,
    ) -> Optional[TranslationSession]:
        """
        Get a session by ID

        Args:
            session_id: Session ID
            user_id: Optional user ID for verification

        Returns:
            TranslationSession: The session or None
        """
        query = (
            select(TranslationSession)
            .options(selectinload(TranslationSession.translations))
            .where(TranslationSession.id == session_id)
        )

        if user_id:
            query = query.where(TranslationSession.user_id == user_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_user_sessions(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Get sessions for a user

        Args:
            user_id: User ID
            page: Page number
            page_size: Items per page
            is_active: Filter by active status

        Returns:
            dict: Paginated session list
        """
        query = (
            select(TranslationSession)
            .options(selectinload(TranslationSession.translations))
            .where(TranslationSession.user_id == user_id)
        )

        if is_active is not None:
            query = query.where(TranslationSession.is_active == is_active)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        # Apply pagination
        offset = (page - 1) * page_size
        query = (
            query.offset(offset)
            .limit(page_size)
            .order_by(TranslationSession.created_at.desc())
        )

        result = await self.db.execute(query)
        sessions = result.scalars().all()

        return {
            "sessions": [s.to_dict() for s in sessions],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }

    async def end_session(
        self,
        session_id: int,
        user_id: int,
    ) -> Optional[TranslationSession]:
        """
        End an active session

        Args:
            session_id: Session ID
            user_id: User ID for verification

        Returns:
            TranslationSession: The ended session or None
        """
        session = await self.get_session_by_id(session_id, user_id)

        if not session or not session.is_active:
            return None

        session.end_session()
        session.update_statistics()

        await self.db.commit()
        await self.db.refresh(session)

        logger.info(f"Ended translation session {session_id}")
        return session

    async def delete_session(
        self,
        session_id: int,
        user_id: int,
    ) -> bool:
        """
        Delete a session and its translations

        Args:
            session_id: Session ID
            user_id: User ID for verification

        Returns:
            bool: True if deleted successfully
        """
        session = await self.get_session_by_id(session_id, user_id)

        if not session:
            return False

        await self.db.delete(session)
        await self.db.commit()

        logger.info(f"Deleted translation session {session_id}")
        return True

    async def _update_session_stats(self, session_id: int) -> None:
        """Update session statistics"""
        session = await self.get_session_by_id(session_id)
        if session:
            session.update_statistics()

    # Statistics

    async def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        """
        Get translation statistics for a user

        Args:
            user_id: User ID

        Returns:
            dict: Translation statistics
        """
        # Total translations
        total_result = await self.db.execute(
            select(func.count(Translation.id)).where(Translation.user_id == user_id)
        )
        total_translations = total_result.scalar() or 0

        # Total sessions
        sessions_result = await self.db.execute(
            select(func.count(TranslationSession.id)).where(
                TranslationSession.user_id == user_id
            )
        )
        total_sessions = sessions_result.scalar() or 0

        # Average confidence
        avg_confidence_result = await self.db.execute(
            select(func.avg(Translation.confidence)).where(
                Translation.user_id == user_id
            )
        )
        avg_confidence = avg_confidence_result.scalar() or 0.0

        # Total with audio
        audio_result = await self.db.execute(
            select(func.count(Translation.id)).where(
                and_(
                    Translation.user_id == user_id,
                    Translation.audio_generated == True,
                )
            )
        )
        total_with_audio = audio_result.scalar() or 0

        # Most common gesture
        most_common_result = await self.db.execute(
            select(
                Translation.original_gesture, func.count(Translation.id).label("count")
            )
            .where(Translation.user_id == user_id)
            .group_by(Translation.original_gesture)
            .order_by(func.count(Translation.id).desc())
            .limit(1)
        )
        most_common_row = most_common_result.first()
        most_common_gesture = most_common_row[0] if most_common_row else None

        # Average duration
        avg_duration_result = await self.db.execute(
            select(func.avg(Translation.duration)).where(Translation.user_id == user_id)
        )
        avg_duration = avg_duration_result.scalar() or 0.0

        return {
            "total_translations": total_translations,
            "total_sessions": total_sessions,
            "avg_confidence": round(avg_confidence, 2),
            "total_with_audio": total_with_audio,
            "most_common_gesture": most_common_gesture,
            "avg_duration": round(avg_duration, 3),
            "total_time_saved": total_translations
            * 5.0,  # Estimate 5 seconds saved per translation
        }

    # Export

    async def export_translations(
        self,
        user_id: int,
        format: str = "json",
        session_ids: Optional[List[int]] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        include_audio_links: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Export translations to a list of dictionaries

        Args:
            user_id: User ID
            format: Export format (json, csv)
            session_ids: Filter by session IDs
            date_from: Filter from date
            date_to: Filter to date
            include_audio_links: Include audio URLs

        Returns:
            list: List of translation dictionaries
        """
        query = select(Translation).where(Translation.user_id == user_id)

        if session_ids:
            query = query.where(Translation.session_id.in_(session_ids))

        if date_from:
            query = query.where(Translation.timestamp >= date_from)

        if date_to:
            query = query.where(Translation.timestamp <= date_to)

        query = query.order_by(Translation.timestamp.desc())

        result = await self.db.execute(query)
        translations = result.scalars().all()

        export_data = []
        for t in translations:
            item = {
                "id": t.id,
                "timestamp": t.timestamp.isoformat() if t.timestamp else None,
                "original_gesture": t.original_gesture,
                "translated_text": t.translated_text,
                "confidence": t.confidence,
                "duration": t.duration,
                "audio_generated": t.audio_generated,
                "session_id": t.session_id,
            }
            if include_audio_links and t.audio_url:
                item["audio_url"] = t.audio_url
            export_data.append(item)

        return export_data
