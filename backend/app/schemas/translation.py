"""
Translation Pydantic Schemas
Request and response validation schemas for translation-related endpoints
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TranslationBase(BaseModel):
    """Base translation schema with common fields"""

    original_gesture: str = Field(..., description="Original gesture name detected")
    translated_text: str = Field(..., description="Translated text output")
    confidence: float = Field(
        ..., ge=0, le=100, description="Recognition confidence percentage"
    )


class TranslationCreate(TranslationBase):
    """Schema for creating a new translation record"""

    session_id: Optional[int] = Field(None, description="Translation session ID")
    gesture_id: Optional[int] = Field(None, description="Gesture ID if matched")
    duration: float = Field(
        default=0.0, ge=0, description="Recognition duration in seconds"
    )
    audio_generated: bool = Field(
        default=False, description="Whether audio was generated"
    )
    audio_url: Optional[str] = Field(
        None, max_length=500, description="URL to audio file"
    )
    frame_count: int = Field(default=1, ge=1, description="Number of frames processed")
    hand_landmarks: Optional[str] = Field(
        None, description="JSON string of hand landmarks"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "original_gesture": "Hello",
                "translated_text": "Hello",
                "confidence": 95.5,
                "duration": 2.3,
                "audio_generated": True,
                "frame_count": 45,
            }
        }
    )


class TranslationUpdate(BaseModel):
    """Schema for updating a translation record"""

    translated_text: Optional[str] = Field(None, description="Updated translated text")
    audio_generated: Optional[bool] = Field(None, description="Audio generation status")
    audio_url: Optional[str] = Field(None, max_length=500, description="Audio URL")


class TranslationResponse(BaseModel):
    """Schema for translation response data"""

    id: int = Field(..., description="Translation ID")
    user_id: int = Field(..., description="User ID who made the translation")
    session_id: Optional[int] = Field(None, description="Session ID")
    gesture_id: Optional[int] = Field(None, description="Gesture ID")
    original_gesture: str = Field(..., description="Original gesture name")
    translated_text: str = Field(..., description="Translated text")
    confidence: float = Field(..., description="Recognition confidence")
    duration: float = Field(..., description="Recognition duration")
    audio_generated: bool = Field(..., description="Audio generation status")
    audio_url: Optional[str] = Field(None, description="Audio URL")
    frame_count: int = Field(..., description="Frames processed")
    timestamp: datetime = Field(..., description="Recognition timestamp")
    created_at: datetime = Field(..., description="Record creation timestamp")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_model(cls, translation) -> "TranslationResponse":
        """Create response from ORM model"""
        return cls(
            id=translation.id,
            user_id=translation.user_id,
            session_id=translation.session_id,
            gesture_id=translation.gesture_id,
            original_gesture=translation.original_gesture,
            translated_text=translation.translated_text,
            confidence=translation.confidence,
            duration=translation.duration,
            audio_generated=translation.audio_generated,
            audio_url=translation.audio_url,
            frame_count=translation.frame_count,
            timestamp=translation.timestamp,
            created_at=translation.created_at,
        )


class TranslationHistoryItem(BaseModel):
    """Schema for translation history item (matching frontend expectations)"""

    id: int = Field(..., description="Translation ID")
    timestamp: str = Field(..., description="Formatted timestamp")
    originalGesture: str = Field(..., description="Original gesture name")
    translatedText: str = Field(..., description="Translated text")
    confidence: float = Field(..., description="Recognition confidence")
    duration: str = Field(..., description="Formatted duration")
    audioGenerated: bool = Field(..., description="Audio generation status")
    sessionId: Optional[str] = Field(None, description="Formatted session ID")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_translation(cls, translation) -> "TranslationHistoryItem":
        """Create history item from translation model"""
        return cls(
            id=translation.id,
            timestamp=translation.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            if translation.timestamp
            else "",
            originalGesture=translation.original_gesture,
            translatedText=translation.translated_text,
            confidence=round(translation.confidence, 1),
            duration=f"{translation.duration:.1f}s",
            audioGenerated=translation.audio_generated,
            sessionId=f"sess_{translation.session_id:03d}"
            if translation.session_id
            else None,
        )


class TranslationListResponse(BaseModel):
    """Schema for paginated translation list response"""

    translations: list[TranslationHistoryItem] = Field(
        ..., description="List of translations"
    )
    total: int = Field(..., description="Total number of translations")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")

    model_config = ConfigDict(from_attributes=True)


class TranslationSessionCreate(BaseModel):
    """Schema for creating a translation session"""

    session_name: Optional[str] = Field(
        None, max_length=200, description="Optional session name"
    )

    model_config = ConfigDict(
        json_schema_extra={"example": {"session_name": "Morning Practice"}}
    )


class TranslationSessionResponse(BaseModel):
    """Schema for translation session response"""

    id: int = Field(..., description="Session ID")
    user_id: int = Field(..., description="User ID")
    session_name: Optional[str] = Field(None, description="Session name")
    start_time: datetime = Field(..., description="Session start time")
    end_time: Optional[datetime] = Field(None, description="Session end time")
    total_gestures: int = Field(..., description="Total gestures recognized")
    total_duration: float = Field(..., description="Total session duration in seconds")
    average_confidence: float = Field(..., description="Average recognition confidence")
    is_active: bool = Field(..., description="Session active status")
    created_at: datetime = Field(..., description="Record creation timestamp")
    translation_count: int = Field(
        default=0, description="Number of translations in session"
    )

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_model(cls, session) -> "TranslationSessionResponse":
        """Create response from ORM model"""
        return cls(
            id=session.id,
            user_id=session.user_id,
            session_name=session.session_name,
            start_time=session.start_time,
            end_time=session.end_time,
            total_gestures=session.total_gestures,
            total_duration=session.total_duration,
            average_confidence=session.average_confidence,
            is_active=session.is_active,
            created_at=session.created_at,
            translation_count=len(session.translations) if session.translations else 0,
        )


class TranslationStats(BaseModel):
    """Schema for translation statistics"""

    total_translations: int = Field(..., description="Total number of translations")
    total_sessions: int = Field(..., description="Total number of sessions")
    avg_confidence: float = Field(..., description="Average confidence across all")
    total_with_audio: int = Field(..., description="Translations with audio generated")
    most_common_gesture: Optional[str] = Field(
        None, description="Most frequently recognized gesture"
    )
    avg_duration: float = Field(default=0.0, description="Average recognition duration")
    total_time_saved: float = Field(
        default=0.0, description="Estimated time saved in seconds"
    )

    model_config = ConfigDict(from_attributes=True)


class TranslationSearchQuery(BaseModel):
    """Schema for translation search parameters"""

    query: Optional[str] = Field(None, description="Search query string")
    session_id: Optional[int] = Field(None, description="Filter by session ID")
    date_from: Optional[datetime] = Field(None, description="Filter from date")
    date_to: Optional[datetime] = Field(None, description="Filter to date")
    min_confidence: Optional[float] = Field(
        None, ge=0, le=100, description="Minimum confidence threshold"
    )
    audio_only: Optional[bool] = Field(None, description="Only translations with audio")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")
    sort_by: str = Field(default="timestamp", description="Sort field")
    sort_order: str = Field(default="desc", description="Sort order (asc/desc)")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "hello",
                "min_confidence": 80,
                "page": 1,
                "page_size": 20,
                "sort_by": "timestamp",
                "sort_order": "desc",
            }
        }
    )


class TranslationExportRequest(BaseModel):
    """Schema for translation export request"""

    session_ids: Optional[list[int]] = Field(
        None, description="Specific session IDs to export"
    )
    date_from: Optional[datetime] = Field(None, description="Export from date")
    date_to: Optional[datetime] = Field(None, description="Export to date")
    format: str = Field(default="json", description="Export format (json, csv, xlsx)")
    include_audio_links: bool = Field(
        default=True, description="Include audio URLs in export"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "date_from": "2024-01-01T00:00:00",
                "date_to": "2024-12-31T23:59:59",
                "format": "csv",
                "include_audio_links": True,
            }
        }
    )


class TranslationExportResponse(BaseModel):
    """Schema for translation export response"""

    success: bool = Field(..., description="Export success status")
    file_url: Optional[str] = Field(None, description="URL to download exported file")
    total_records: int = Field(..., description="Number of records exported")
    format: str = Field(..., description="Export format")
    message: str = Field(..., description="Response message")

    model_config = ConfigDict(from_attributes=True)
