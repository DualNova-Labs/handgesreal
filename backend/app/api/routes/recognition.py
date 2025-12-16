"""
Recognition API Routes
Handles real-time gesture recognition via REST and WebSocket endpoints
"""

import base64
import json
import time
import uuid
from datetime import datetime
from typing import Optional

import numpy as np
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db, get_db_context
from app.core.security import get_current_user
from app.models.gesture import Gesture
from app.models.translation import Translation, TranslationSession
from app.models.user import User
from app.schemas.recognition import (
    BatchRecognitionRequest,
    BatchRecognitionResponse,
    FrameData,
    GestureHistoryEntry,
    HandData,
    RecognitionConfig,
    RecognitionRequest,
    RecognitionResponse,
    RecognitionResult,
    RecognitionSession,
    WebSocketMessage,
    WebSocketMessageType,
)

router = APIRouter()

# Store active WebSocket connections and sessions
active_connections: dict[str, WebSocket] = {}
active_sessions: dict[str, RecognitionSession] = {}


class ConnectionManager:
    """Manages WebSocket connections for real-time recognition"""

    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}
        self.sessions: dict[str, dict] = {}

    async def connect(self, websocket: WebSocket, session_id: str):
        """Accept and store a new WebSocket connection"""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        self.sessions[session_id] = {
            "connected_at": datetime.utcnow(),
            "frames_processed": 0,
            "recognitions": 0,
            "total_confidence": 0.0,
        }

    def disconnect(self, session_id: str):
        """Remove a WebSocket connection"""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
        if session_id in self.sessions:
            del self.sessions[session_id]

    async def send_message(self, session_id: str, message: dict):
        """Send a message to a specific connection"""
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_json(message)

    async def broadcast(self, message: dict):
        """Broadcast a message to all connections"""
        for connection in self.active_connections.values():
            await connection.send_json(message)

    def get_session_stats(self, session_id: str) -> Optional[dict]:
        """Get statistics for a session"""
        return self.sessions.get(session_id)

    def update_session_stats(
        self, session_id: str, recognized: bool, confidence: float = 0.0
    ):
        """Update session statistics"""
        if session_id in self.sessions:
            self.sessions[session_id]["frames_processed"] += 1
            if recognized:
                self.sessions[session_id]["recognitions"] += 1
                self.sessions[session_id]["total_confidence"] += confidence


manager = ConnectionManager()


async def get_model_service(request: Request):
    """Get the ML model service from app state"""
    return request.app.state.model_service


@router.post("/recognize", response_model=RecognitionResponse)
async def recognize_gesture(
    recognition_request: RecognitionRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Recognize a gesture from a single frame

    - **frame**: Base64 encoded image data
    - **session_id**: Optional session ID for tracking
    - **include_landmarks**: Whether to include hand landmark data
    - **include_audio**: Whether to generate audio for the recognized gesture
    """
    start_time = time.time()

    try:
        # Get model service
        model_service = await get_model_service(request)

        # Decode image data
        image_data = recognition_request.frame.image_data
        if image_data.startswith("data:"):
            # Remove data URL prefix
            image_data = image_data.split(",")[1]

        image_bytes = base64.b64decode(image_data)

        # Process the image and detect hands
        detection_result = await model_service.detect_hands(image_bytes)

        if not detection_result["hand_detected"]:
            processing_time = (time.time() - start_time) * 1000
            return RecognitionResponse(
                success=False,
                result=None,
                hand_detected=False,
                hands_data=None,
                processing_time=processing_time,
                session_id=recognition_request.session_id,
                error_message="No hand detected in the image",
            )

        # Classify the gesture
        classification_result = await model_service.classify_gesture(
            detection_result["landmarks"]
        )

        if not classification_result["recognized"]:
            processing_time = (time.time() - start_time) * 1000
            return RecognitionResponse(
                success=False,
                result=None,
                hand_detected=True,
                hands_data=detection_result.get("hands_data")
                if recognition_request.include_landmarks
                else None,
                processing_time=processing_time,
                session_id=recognition_request.session_id,
                error_message="Could not recognize the gesture",
            )

        # Check confidence threshold
        confidence_threshold = (
            recognition_request.confidence_threshold or settings.CONFIDENCE_THRESHOLD
        )
        if classification_result["confidence"] < confidence_threshold:
            processing_time = (time.time() - start_time) * 1000
            return RecognitionResponse(
                success=False,
                result=None,
                hand_detected=True,
                hands_data=detection_result.get("hands_data")
                if recognition_request.include_landmarks
                else None,
                processing_time=processing_time,
                session_id=recognition_request.session_id,
                error_message=f"Confidence {classification_result['confidence']:.2f} below threshold {confidence_threshold}",
            )

        # Look up gesture in database
        gesture_result = await db.execute(
            select(Gesture).where(Gesture.name == classification_result["gesture"])
        )
        gesture = gesture_result.scalar_one_or_none()

        # Create recognition result
        result = RecognitionResult(
            gesture=classification_result["gesture"],
            confidence=classification_result["confidence"]
            * 100,  # Convert to percentage
            translated_text=classification_result.get(
                "translated_text", classification_result["gesture"]
            ),
            gesture_id=gesture.id if gesture else None,
        )

        # Generate audio if requested
        audio_url = None
        if recognition_request.include_audio:
            try:
                tts_service = request.app.state.get("tts_service")
                if tts_service:
                    audio_url = await tts_service.generate_audio(result.translated_text)
            except Exception:
                pass  # Audio generation is optional

        # Save translation to database
        processing_time = (time.time() - start_time) * 1000

        translation = Translation(
            user_id=current_user.id,
            gesture_id=gesture.id if gesture else None,
            original_gesture=result.gesture,
            translated_text=result.translated_text,
            confidence=result.confidence,
            duration=processing_time / 1000,
            audio_generated=audio_url is not None,
            audio_url=audio_url,
            frame_count=1,
        )
        db.add(translation)

        # Increment gesture recognition count
        if gesture:
            gesture.recognition_count += 1

        await db.commit()

        return RecognitionResponse(
            success=True,
            result=result,
            hand_detected=True,
            hands_data=detection_result.get("hands_data")
            if recognition_request.include_landmarks
            else None,
            processing_time=processing_time,
            audio_url=audio_url,
            session_id=recognition_request.session_id,
        )

    except Exception as e:
        processing_time = (time.time() - start_time) * 1000
        return RecognitionResponse(
            success=False,
            result=None,
            hand_detected=False,
            hands_data=None,
            processing_time=processing_time,
            session_id=recognition_request.session_id,
            error_message=str(e),
        )


@router.post("/recognize/batch", response_model=BatchRecognitionResponse)
async def recognize_gesture_batch(
    batch_request: BatchRecognitionRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Recognize gestures from multiple frames

    Useful for processing a sequence of frames to improve recognition accuracy
    """
    start_time = time.time()
    results = []
    successful_count = 0
    total_confidence = 0.0

    model_service = await get_model_service(request)

    for frame in batch_request.frames:
        try:
            # Decode image
            image_data = frame.image_data
            if image_data.startswith("data:"):
                image_data = image_data.split(",")[1]
            image_bytes = base64.b64decode(image_data)

            # Detect and classify
            detection_result = await model_service.detect_hands(image_bytes)

            if detection_result["hand_detected"]:
                classification = await model_service.classify_gesture(
                    detection_result["landmarks"]
                )

                if classification["recognized"]:
                    result = RecognitionResult(
                        gesture=classification["gesture"],
                        confidence=classification["confidence"] * 100,
                        translated_text=classification.get(
                            "translated_text", classification["gesture"]
                        ),
                    )
                    results.append(
                        RecognitionResponse(
                            success=True,
                            result=result,
                            hand_detected=True,
                            processing_time=0,
                        )
                    )
                    successful_count += 1
                    total_confidence += classification["confidence"] * 100
                else:
                    results.append(
                        RecognitionResponse(
                            success=False,
                            result=None,
                            hand_detected=True,
                            processing_time=0,
                            error_message="Gesture not recognized",
                        )
                    )
            else:
                results.append(
                    RecognitionResponse(
                        success=False,
                        result=None,
                        hand_detected=False,
                        processing_time=0,
                        error_message="No hand detected",
                    )
                )
        except Exception as e:
            results.append(
                RecognitionResponse(
                    success=False,
                    result=None,
                    hand_detected=False,
                    processing_time=0,
                    error_message=str(e),
                )
            )

    total_time = (time.time() - start_time) * 1000
    avg_confidence = (
        total_confidence / successful_count if successful_count > 0 else 0.0
    )

    return BatchRecognitionResponse(
        success=successful_count > 0,
        results=results,
        total_frames=len(batch_request.frames),
        successful_recognitions=successful_count,
        avg_confidence=avg_confidence,
        total_processing_time=total_time,
    )


@router.post("/recognize/image")
async def recognize_from_uploaded_image(
    request: Request,
    file: UploadFile = File(...),
    include_landmarks: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Recognize a gesture from an uploaded image file
    """
    start_time = time.time()

    # Validate file type
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an image",
        )

    try:
        # Read image data
        image_bytes = await file.read()

        # Get model service
        model_service = await get_model_service(request)

        # Process the image
        detection_result = await model_service.detect_hands(image_bytes)

        if not detection_result["hand_detected"]:
            processing_time = (time.time() - start_time) * 1000
            return {
                "success": False,
                "hand_detected": False,
                "processing_time": processing_time,
                "error": "No hand detected in the image",
            }

        classification_result = await model_service.classify_gesture(
            detection_result["landmarks"]
        )

        processing_time = (time.time() - start_time) * 1000

        if not classification_result["recognized"]:
            return {
                "success": False,
                "hand_detected": True,
                "processing_time": processing_time,
                "error": "Could not recognize the gesture",
            }

        return {
            "success": True,
            "hand_detected": True,
            "gesture": classification_result["gesture"],
            "confidence": classification_result["confidence"] * 100,
            "translated_text": classification_result.get(
                "translated_text", classification_result["gesture"]
            ),
            "processing_time": processing_time,
            "landmarks": detection_result.get("landmarks")
            if include_landmarks
            else None,
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing image: {str(e)}",
        )


@router.get("/config", response_model=RecognitionConfig)
async def get_recognition_config():
    """
    Get current recognition configuration settings
    """
    return RecognitionConfig(
        confidence_threshold=settings.CONFIDENCE_THRESHOLD,
        max_hands=settings.MAX_HANDS,
        min_detection_confidence=settings.MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=settings.MIN_TRACKING_CONFIDENCE,
        enable_tts=True,
        tts_language=settings.TTS_LANGUAGE,
        continuous_mode=True,
        frame_skip=0,
    )


@router.post("/session/start")
async def start_recognition_session(
    session_name: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Start a new recognition session for tracking
    """
    # Create database session record
    db_session = TranslationSession(
        user_id=current_user.id,
        session_name=session_name,
        is_active=True,
    )
    db.add(db_session)
    await db.commit()
    await db.refresh(db_session)

    # Generate session ID for WebSocket
    session_id = f"session_{db_session.id}"

    return {
        "success": True,
        "session_id": session_id,
        "db_session_id": db_session.id,
        "message": "Recognition session started",
    }


@router.post("/session/{session_id}/end")
async def end_recognition_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    End a recognition session
    """
    result = await db.execute(
        select(TranslationSession).where(
            TranslationSession.id == session_id,
            TranslationSession.user_id == current_user.id,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    # End the session
    session.end_session()
    session.update_statistics()

    await db.commit()
    await db.refresh(session)

    return {
        "success": True,
        "session_id": session_id,
        "total_gestures": session.total_gestures,
        "total_duration": session.total_duration,
        "average_confidence": session.average_confidence,
    }


@router.websocket("/ws/{session_id}")
async def websocket_recognition(
    websocket: WebSocket,
    session_id: str,
):
    """
    WebSocket endpoint for real-time gesture recognition

    Connect to this endpoint to stream video frames and receive
    recognition results in real-time.

    Message format:
    - Send: {"type": "frame", "payload": {"image_data": "base64..."}}
    - Receive: {"type": "recognition", "payload": {"gesture": "...", "confidence": ...}}
    """
    await manager.connect(websocket, session_id)

    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message = json.loads(data)

            message_type = message.get("type")

            if message_type == "heartbeat":
                # Respond to heartbeat
                await manager.send_message(
                    session_id,
                    {
                        "type": "heartbeat",
                        "payload": {"status": "alive"},
                        "timestamp": datetime.utcnow().isoformat(),
                    },
                )

            elif message_type == "frame":
                # Process frame for recognition
                payload = message.get("payload", {})
                image_data = payload.get("image_data")

                if not image_data:
                    await manager.send_message(
                        session_id,
                        {
                            "type": "error",
                            "payload": {"error": "No image data provided"},
                            "timestamp": datetime.utcnow().isoformat(),
                        },
                    )
                    continue

                # Simulate recognition (in production, use actual model service)
                # This would be replaced with actual model inference
                try:
                    # For demo purposes, return a simulated result
                    # In production: result = await model_service.process_frame(image_data)
                    result = await simulate_recognition(image_data)

                    manager.update_session_stats(
                        session_id,
                        recognized=result["success"],
                        confidence=result.get("confidence", 0),
                    )

                    await manager.send_message(
                        session_id,
                        {
                            "type": "recognition",
                            "payload": result,
                            "timestamp": datetime.utcnow().isoformat(),
                            "session_id": session_id,
                        },
                    )

                except Exception as e:
                    await manager.send_message(
                        session_id,
                        {
                            "type": "error",
                            "payload": {"error": str(e)},
                            "timestamp": datetime.utcnow().isoformat(),
                        },
                    )

            elif message_type == "config":
                # Update recognition config for this session
                payload = message.get("payload", {})
                await manager.send_message(
                    session_id,
                    {
                        "type": "config",
                        "payload": {"status": "config_updated", **payload},
                        "timestamp": datetime.utcnow().isoformat(),
                    },
                )

            elif message_type == "end_session":
                # End the session
                stats = manager.get_session_stats(session_id)
                await manager.send_message(
                    session_id,
                    {
                        "type": "session_ended",
                        "payload": {
                            "session_id": session_id,
                            "stats": stats,
                        },
                        "timestamp": datetime.utcnow().isoformat(),
                    },
                )
                break

    except WebSocketDisconnect:
        manager.disconnect(session_id)
    except Exception as e:
        manager.disconnect(session_id)
        raise


async def simulate_recognition(image_data: str) -> dict:
    """
    Simulate gesture recognition for demo/testing purposes

    In production, this would be replaced with actual model inference
    """
    import random

    # Simulate processing time
    await asyncio.sleep(0.05)

    # Randomly decide if hand is detected
    hand_detected = random.random() > 0.2

    if not hand_detected:
        return {
            "success": False,
            "hand_detected": False,
            "error": "No hand detected",
        }

    # Randomly decide if gesture is recognized
    recognized = random.random() > 0.3

    if not recognized:
        return {
            "success": False,
            "hand_detected": True,
            "error": "Gesture not recognized",
        }

    # Return simulated recognition result
    gestures = ["Hello", "Thank You", "Please", "Good Morning", "Help", "Yes", "No"]
    gesture = random.choice(gestures)
    confidence = 75 + random.random() * 25  # 75-100% confidence

    return {
        "success": True,
        "hand_detected": True,
        "gesture": gesture,
        "confidence": confidence,
        "translated_text": gesture,
    }


# Import asyncio for simulation
import asyncio


@router.get("/sessions/active")
async def get_active_sessions():
    """
    Get list of active WebSocket sessions (admin/debug endpoint)
    """
    return {
        "active_sessions": len(manager.active_connections),
        "sessions": list(manager.sessions.keys()),
    }


@router.get("/demo/gestures")
async def get_demo_gestures():
    """
    Get list of gestures for demo/testing purposes
    """
    return {
        "gestures": [
            {"name": "Hello", "description": "Wave hand greeting"},
            {"name": "Thank You", "description": "Express gratitude"},
            {"name": "Please", "description": "Polite request"},
            {"name": "Good Morning", "description": "Morning greeting"},
            {"name": "Help", "description": "Request assistance"},
            {"name": "Yes", "description": "Affirmative response"},
            {"name": "No", "description": "Negative response"},
            {"name": "I Love You", "description": "Expression of affection"},
        ]
    }
