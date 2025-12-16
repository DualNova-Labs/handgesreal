"""
Recognition Pydantic Schemas
Request and response validation schemas for gesture recognition endpoints
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class HandLandmark(BaseModel):
    """Schema for a single hand landmark point"""

    x: float = Field(..., description="X coordinate (0-1 normalized)")
    y: float = Field(..., description="Y coordinate (0-1 normalized)")
    z: float = Field(..., description="Z coordinate (depth)")
    visibility: Optional[float] = Field(None, description="Landmark visibility score")

    model_config = ConfigDict(from_attributes=True)


class HandData(BaseModel):
    """Schema for detected hand data"""

    landmarks: list[HandLandmark] = Field(
        ..., min_length=21, max_length=21, description="21 hand landmark points"
    )
    handedness: str = Field(..., description="Left or Right hand")
    confidence: float = Field(..., ge=0, le=1, description="Detection confidence")
    bounding_box: Optional[dict] = Field(None, description="Hand bounding box")

    model_config = ConfigDict(from_attributes=True)


class FrameData(BaseModel):
    """Schema for a single video frame for recognition"""

    image_data: str = Field(..., description="Base64 encoded image data (JPEG/PNG)")
    timestamp: Optional[float] = Field(None, description="Frame timestamp in seconds")
    frame_number: Optional[int] = Field(None, description="Frame sequence number")
    width: Optional[int] = Field(None, description="Image width in pixels")
    height: Optional[int] = Field(None, description="Image height in pixels")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "image_data": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
                "timestamp": 1.5,
                "frame_number": 45,
                "width": 640,
                "height": 480,
            }
        }
    )


class RecognitionRequest(BaseModel):
    """Schema for gesture recognition request"""

    frame: FrameData = Field(..., description="Video frame data for recognition")
    session_id: Optional[str] = Field(None, description="Recognition session ID")
    include_landmarks: bool = Field(
        default=False, description="Include hand landmarks in response"
    )
    include_audio: bool = Field(
        default=False, description="Generate audio for recognized gesture"
    )
    confidence_threshold: Optional[float] = Field(
        None, ge=0, le=1, description="Minimum confidence threshold"
    )

    model_config = ConfigDict(from_attributes=True)


class RecognitionResult(BaseModel):
    """Schema for a single gesture recognition result"""

    gesture: str = Field(..., description="Recognized gesture name")
    confidence: float = Field(
        ..., ge=0, le=100, description="Recognition confidence percentage"
    )
    translated_text: str = Field(..., description="Translated text output")
    gesture_id: Optional[int] = Field(None, description="Gesture ID if matched")

    model_config = ConfigDict(from_attributes=True)


class RecognitionResponse(BaseModel):
    """Schema for gesture recognition response"""

    success: bool = Field(..., description="Recognition success status")
    result: Optional[RecognitionResult] = Field(
        None, description="Recognition result if successful"
    )
    hand_detected: bool = Field(..., description="Whether a hand was detected")
    hands_data: Optional[list[HandData]] = Field(
        None, description="Detected hand landmarks"
    )
    processing_time: float = Field(..., description="Processing time in milliseconds")
    audio_url: Optional[str] = Field(None, description="URL to generated audio file")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Response timestamp"
    )
    session_id: Optional[str] = Field(None, description="Session ID for tracking")
    error_message: Optional[str] = Field(
        None, description="Error message if recognition failed"
    )

    model_config = ConfigDict(from_attributes=True)


class WebSocketMessageType(str, Enum):
    """WebSocket message types"""

    CONNECT = "connect"
    DISCONNECT = "disconnect"
    FRAME = "frame"
    RECOGNITION = "recognition"
    ERROR = "error"
    HEARTBEAT = "heartbeat"
    START_SESSION = "start_session"
    END_SESSION = "end_session"
    CONFIG = "config"


class WebSocketMessage(BaseModel):
    """Schema for WebSocket communication messages"""

    type: WebSocketMessageType = Field(..., description="Message type")
    payload: Optional[dict] = Field(None, description="Message payload")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Message timestamp"
    )
    session_id: Optional[str] = Field(None, description="Session ID")
    sequence: Optional[int] = Field(None, description="Message sequence number")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def create_recognition(
        cls, result: RecognitionResult, session_id: str = None
    ) -> "WebSocketMessage":
        """Create a recognition result message"""
        return cls(
            type=WebSocketMessageType.RECOGNITION,
            payload=result.model_dump(),
            session_id=session_id,
        )

    @classmethod
    def create_error(cls, message: str, session_id: str = None) -> "WebSocketMessage":
        """Create an error message"""
        return cls(
            type=WebSocketMessageType.ERROR,
            payload={"error": message},
            session_id=session_id,
        )

    @classmethod
    def create_heartbeat(cls, session_id: str = None) -> "WebSocketMessage":
        """Create a heartbeat message"""
        return cls(
            type=WebSocketMessageType.HEARTBEAT,
            payload={"status": "alive"},
            session_id=session_id,
        )


class RecognitionSession(BaseModel):
    """Schema for recognition session management"""

    session_id: str = Field(..., description="Unique session identifier")
    user_id: Optional[int] = Field(None, description="User ID if authenticated")
    started_at: datetime = Field(
        default_factory=datetime.utcnow, description="Session start time"
    )
    is_active: bool = Field(default=True, description="Session active status")
    total_frames: int = Field(default=0, description="Total frames processed")
    total_recognitions: int = Field(
        default=0, description="Total successful recognitions"
    )
    avg_confidence: float = Field(
        default=0.0, description="Average recognition confidence"
    )
    config: Optional[dict] = Field(None, description="Session configuration")

    model_config = ConfigDict(from_attributes=True)


class RecognitionConfig(BaseModel):
    """Schema for recognition configuration"""

    confidence_threshold: float = Field(
        default=0.7, ge=0, le=1, description="Minimum confidence threshold"
    )
    max_hands: int = Field(default=2, ge=1, le=4, description="Maximum hands to detect")
    min_detection_confidence: float = Field(
        default=0.7, ge=0, le=1, description="MediaPipe detection confidence"
    )
    min_tracking_confidence: float = Field(
        default=0.5, ge=0, le=1, description="MediaPipe tracking confidence"
    )
    enable_tts: bool = Field(
        default=True, description="Enable text-to-speech for recognized gestures"
    )
    tts_language: str = Field(default="en", description="TTS language code")
    continuous_mode: bool = Field(
        default=True, description="Continuous recognition mode"
    )
    frame_skip: int = Field(
        default=0, ge=0, le=10, description="Frames to skip between processing"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "confidence_threshold": 0.7,
                "max_hands": 2,
                "min_detection_confidence": 0.7,
                "min_tracking_confidence": 0.5,
                "enable_tts": True,
                "tts_language": "en",
                "continuous_mode": True,
                "frame_skip": 0,
            }
        }
    )


class BatchRecognitionRequest(BaseModel):
    """Schema for batch recognition of multiple frames"""

    frames: list[FrameData] = Field(
        ..., min_length=1, max_length=30, description="List of frames to process"
    )
    session_id: Optional[str] = Field(None, description="Recognition session ID")
    config: Optional[RecognitionConfig] = Field(
        None, description="Recognition configuration"
    )

    model_config = ConfigDict(from_attributes=True)


class BatchRecognitionResponse(BaseModel):
    """Schema for batch recognition response"""

    success: bool = Field(..., description="Overall success status")
    results: list[RecognitionResponse] = Field(
        ..., description="Recognition results for each frame"
    )
    total_frames: int = Field(..., description="Total frames processed")
    successful_recognitions: int = Field(
        ..., description="Number of successful recognitions"
    )
    avg_confidence: float = Field(
        ..., description="Average confidence across all recognitions"
    )
    total_processing_time: float = Field(
        ..., description="Total processing time in milliseconds"
    )

    model_config = ConfigDict(from_attributes=True)


class GestureHistoryEntry(BaseModel):
    """Schema for recognition history entry (matching frontend expectations)"""

    id: int = Field(..., description="Entry ID")
    gesture: str = Field(..., description="Recognized gesture")
    confidence: float = Field(..., description="Recognition confidence")
    timestamp: str = Field(..., description="Recognition timestamp")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_recognition(
        cls, id: int, result: RecognitionResult
    ) -> "GestureHistoryEntry":
        """Create history entry from recognition result"""
        return cls(
            id=id,
            gesture=result.gesture,
            confidence=result.confidence,
            timestamp=datetime.utcnow().strftime("%H:%M:%S"),
        )
