"""
Recognition Service
Handles real-time gesture recognition operations and session management
"""

import asyncio
import base64
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.gesture import Gesture
from app.models.translation import Translation, TranslationSession


class RecognitionService:
    """
    Service for managing gesture recognition operations

    This service handles:
    - Single frame recognition
    - Batch recognition
    - Session management
    - Recognition statistics
    """

    def __init__(self, db: AsyncSession, model_service=None):
        self.db = db
        self.model_service = model_service
        self.active_sessions: Dict[str, Dict] = {}

    async def recognize_frame(
        self,
        image_data: str,
        user_id: int,
        session_id: Optional[int] = None,
        include_landmarks: bool = False,
        confidence_threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Recognize gesture from a single frame

        Args:
            image_data: Base64 encoded image data
            user_id: User ID performing recognition
            session_id: Optional session ID for tracking
            include_landmarks: Whether to include landmark data
            confidence_threshold: Custom confidence threshold

        Returns:
            dict: Recognition results
        """
        start_time = time.time()
        threshold = confidence_threshold or settings.CONFIDENCE_THRESHOLD

        try:
            # Decode image
            if image_data.startswith("data:"):
                image_data = image_data.split(",")[1]

            image_bytes = base64.b64decode(image_data)

            # Use model service for detection and classification
            if self.model_service:
                # Detect hands
                detection_result = await self.model_service.detect_hands(image_bytes)

                if not detection_result.get("hand_detected"):
                    return self._create_response(
                        success=False,
                        hand_detected=False,
                        processing_time=(time.time() - start_time) * 1000,
                        error="No hand detected",
                    )

                # Classify gesture
                landmarks = detection_result.get("landmarks")
                classification = await self.model_service.classify_gesture(landmarks)

                if not classification.get("recognized"):
                    return self._create_response(
                        success=False,
                        hand_detected=True,
                        processing_time=(time.time() - start_time) * 1000,
                        error="Gesture not recognized",
                        landmarks=landmarks if include_landmarks else None,
                    )

                # Check confidence threshold
                confidence = classification.get("confidence", 0)
                if confidence < threshold:
                    return self._create_response(
                        success=False,
                        hand_detected=True,
                        processing_time=(time.time() - start_time) * 1000,
                        error=f"Confidence {confidence:.2f} below threshold {threshold}",
                        landmarks=landmarks if include_landmarks else None,
                    )

                # Get gesture from database
                gesture_name = classification.get("gesture")
                gesture = await self._get_gesture_by_name(gesture_name)

                # Save translation record
                translation = await self._save_translation(
                    user_id=user_id,
                    session_id=session_id,
                    gesture=gesture,
                    gesture_name=gesture_name,
                    translated_text=classification.get("translated_text", gesture_name),
                    confidence=confidence * 100,
                    duration=(time.time() - start_time),
                )

                return self._create_response(
                    success=True,
                    hand_detected=True,
                    gesture=gesture_name,
                    confidence=confidence * 100,
                    translated_text=classification.get("translated_text", gesture_name),
                    gesture_id=gesture.id if gesture else None,
                    translation_id=translation.id if translation else None,
                    processing_time=(time.time() - start_time) * 1000,
                    landmarks=landmarks if include_landmarks else None,
                )

            else:
                # Simulate recognition for demo mode
                return await self._simulate_recognition(
                    user_id, session_id, start_time, include_landmarks
                )

        except Exception as e:
            logger.error(f"Recognition error: {e}")
            return self._create_response(
                success=False,
                hand_detected=False,
                processing_time=(time.time() - start_time) * 1000,
                error=str(e),
            )

    async def recognize_batch(
        self,
        frames: List[str],
        user_id: int,
        session_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Recognize gestures from multiple frames

        Args:
            frames: List of base64 encoded images
            user_id: User ID
            session_id: Optional session ID

        Returns:
            dict: Batch recognition results
        """
        results = []
        successful_count = 0
        total_confidence = 0.0
        start_time = time.time()

        for frame in frames:
            result = await self.recognize_frame(
                image_data=frame,
                user_id=user_id,
                session_id=session_id,
            )
            results.append(result)

            if result.get("success"):
                successful_count += 1
                total_confidence += result.get("confidence", 0)

        total_time = (time.time() - start_time) * 1000
        avg_confidence = (
            total_confidence / successful_count if successful_count > 0 else 0
        )

        return {
            "success": successful_count > 0,
            "results": results,
            "total_frames": len(frames),
            "successful_recognitions": successful_count,
            "avg_confidence": avg_confidence,
            "total_processing_time": total_time,
        }

    async def start_session(
        self,
        user_id: int,
        session_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Start a new recognition session

        Args:
            user_id: User ID
            session_name: Optional session name

        Returns:
            dict: Session information
        """
        # Create database session record
        db_session = TranslationSession(
            user_id=user_id,
            session_name=session_name,
            is_active=True,
        )
        self.db.add(db_session)
        await self.db.commit()
        await self.db.refresh(db_session)

        # Generate session ID for tracking
        session_id = f"session_{db_session.id}"

        # Store in active sessions
        self.active_sessions[session_id] = {
            "db_session_id": db_session.id,
            "user_id": user_id,
            "started_at": datetime.utcnow(),
            "frames_processed": 0,
            "recognitions": 0,
            "total_confidence": 0.0,
        }

        logger.info(f"Started recognition session: {session_id}")

        return {
            "success": True,
            "session_id": session_id,
            "db_session_id": db_session.id,
        }

    async def end_session(
        self,
        session_id: str,
        user_id: int,
    ) -> Dict[str, Any]:
        """
        End a recognition session

        Args:
            session_id: Session ID to end
            user_id: User ID for verification

        Returns:
            dict: Session summary
        """
        # Get session info
        session_info = self.active_sessions.get(session_id)

        if not session_info:
            return {"success": False, "error": "Session not found"}

        if session_info.get("user_id") != user_id:
            return {"success": False, "error": "Unauthorized"}

        # Update database session
        db_session_id = session_info.get("db_session_id")
        if db_session_id:
            result = await self.db.execute(
                select(TranslationSession).where(TranslationSession.id == db_session_id)
            )
            db_session = result.scalar_one_or_none()

            if db_session:
                db_session.end_session()
                db_session.update_statistics()
                await self.db.commit()

        # Calculate session stats
        recognitions = session_info.get("recognitions", 0)
        total_confidence = session_info.get("total_confidence", 0)
        avg_confidence = total_confidence / recognitions if recognitions > 0 else 0

        # Remove from active sessions
        del self.active_sessions[session_id]

        logger.info(f"Ended recognition session: {session_id}")

        return {
            "success": True,
            "session_id": session_id,
            "total_frames": session_info.get("frames_processed", 0),
            "total_recognitions": recognitions,
            "avg_confidence": avg_confidence,
        }

    async def _get_gesture_by_name(self, name: str) -> Optional[Gesture]:
        """Get gesture from database by name"""
        result = await self.db.execute(select(Gesture).where(Gesture.name == name))
        return result.scalar_one_or_none()

    async def _save_translation(
        self,
        user_id: int,
        session_id: Optional[int],
        gesture: Optional[Gesture],
        gesture_name: str,
        translated_text: str,
        confidence: float,
        duration: float,
    ) -> Optional[Translation]:
        """Save translation record to database"""
        try:
            translation = Translation(
                user_id=user_id,
                session_id=session_id,
                gesture_id=gesture.id if gesture else None,
                original_gesture=gesture_name,
                translated_text=translated_text,
                confidence=confidence,
                duration=duration,
                audio_generated=False,
                frame_count=1,
            )
            self.db.add(translation)

            # Update gesture recognition count
            if gesture:
                gesture.recognition_count += 1

            await self.db.commit()
            await self.db.refresh(translation)

            return translation

        except Exception as e:
            logger.error(f"Error saving translation: {e}")
            return None

    async def _simulate_recognition(
        self,
        user_id: int,
        session_id: Optional[int],
        start_time: float,
        include_landmarks: bool,
    ) -> Dict[str, Any]:
        """Simulate recognition for demo/testing"""
        import random

        # Simulate processing delay
        await asyncio.sleep(0.05)

        # Randomly simulate results
        hand_detected = random.random() > 0.2
        recognized = hand_detected and random.random() > 0.3

        if not hand_detected:
            return self._create_response(
                success=False,
                hand_detected=False,
                processing_time=(time.time() - start_time) * 1000,
                error="No hand detected (simulated)",
            )

        if not recognized:
            return self._create_response(
                success=False,
                hand_detected=True,
                processing_time=(time.time() - start_time) * 1000,
                error="Gesture not recognized (simulated)",
            )

        # Return simulated recognition
        gestures = ["Hello", "Thank You", "Please", "Good Morning", "Help", "Yes", "No"]
        gesture = random.choice(gestures)
        confidence = 75 + random.random() * 25

        return self._create_response(
            success=True,
            hand_detected=True,
            gesture=gesture,
            confidence=confidence,
            translated_text=gesture,
            processing_time=(time.time() - start_time) * 1000,
            simulated=True,
        )

    def _create_response(
        self,
        success: bool,
        hand_detected: bool,
        processing_time: float,
        gesture: Optional[str] = None,
        confidence: Optional[float] = None,
        translated_text: Optional[str] = None,
        gesture_id: Optional[int] = None,
        translation_id: Optional[int] = None,
        landmarks: Optional[List] = None,
        error: Optional[str] = None,
        simulated: bool = False,
    ) -> Dict[str, Any]:
        """Create standardized response dictionary"""
        response = {
            "success": success,
            "hand_detected": hand_detected,
            "processing_time_ms": processing_time,
            "timestamp": datetime.utcnow().isoformat(),
        }

        if gesture:
            response["gesture"] = gesture
        if confidence is not None:
            response["confidence"] = confidence
        if translated_text:
            response["translated_text"] = translated_text
        if gesture_id:
            response["gesture_id"] = gesture_id
        if translation_id:
            response["translation_id"] = translation_id
        if landmarks:
            response["landmarks"] = landmarks
        if error:
            response["error"] = error
        if simulated:
            response["simulated"] = simulated

        return response

    def get_active_sessions_count(self) -> int:
        """Get count of active sessions"""
        return len(self.active_sessions)

    def get_session_info(self, session_id: str) -> Optional[Dict]:
        """Get information about an active session"""
        return self.active_sessions.get(session_id)

    def update_session_stats(
        self,
        session_id: str,
        recognized: bool,
        confidence: float = 0.0,
    ) -> None:
        """Update session statistics"""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]["frames_processed"] += 1
            if recognized:
                self.active_sessions[session_id]["recognitions"] += 1
                self.active_sessions[session_id]["total_confidence"] += confidence
