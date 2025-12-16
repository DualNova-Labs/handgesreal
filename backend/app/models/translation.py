"""
Translation Database Models
Defines models for translation sessions and individual translation records
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class TranslationSession(Base):
    """
    Translation session model for grouping related translations

    Attributes:
        id: Primary key
        user_id: Foreign key to user who created the session
        session_name: Optional name for the session
        start_time: When the session started
        end_time: When the session ended
        total_gestures: Total number of gestures recognized
        total_duration: Total session duration in seconds
        average_confidence: Average confidence across all translations
        is_active: Whether the session is currently active
        created_at: Creation timestamp
    """

    __tablename__ = "translation_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # User relationship
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    # Session metadata
    session_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    start_time: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Statistics
    total_gestures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_duration: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    average_confidence: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False
    )

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    user = relationship("User", back_populates="translation_sessions")
    translations = relationship(
        "Translation", back_populates="session", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<TranslationSession(id={self.id}, user_id={self.user_id}, is_active={self.is_active})>"

    def to_dict(self) -> dict:
        """Convert session to dictionary representation"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "session_name": self.session_name,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "total_gestures": self.total_gestures,
            "total_duration": self.total_duration,
            "average_confidence": self.average_confidence,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "translation_count": len(self.translations) if self.translations else 0,
        }

    def end_session(self) -> None:
        """End the current session"""
        self.is_active = False
        self.end_time = datetime.utcnow()
        if self.start_time:
            self.total_duration = (self.end_time - self.start_time).total_seconds()

    def update_statistics(self) -> None:
        """Update session statistics based on translations"""
        if self.translations:
            self.total_gestures = len(self.translations)
            total_confidence = sum(t.confidence for t in self.translations)
            self.average_confidence = total_confidence / self.total_gestures


class Translation(Base):
    """
    Translation model for storing individual gesture recognition results

    Attributes:
        id: Primary key
        user_id: Foreign key to user who performed the translation
        session_id: Foreign key to translation session
        gesture_id: Foreign key to recognized gesture
        original_gesture: The gesture name that was detected
        translated_text: The translated text output
        confidence: Recognition confidence percentage (0-100)
        duration: Time taken for recognition in seconds
        audio_generated: Whether audio was generated for this translation
        audio_url: URL to generated audio file
        frame_count: Number of frames processed
        hand_landmarks: JSON string of detected hand landmarks
        timestamp: When the translation occurred
        created_at: Creation timestamp
    """

    __tablename__ = "translations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # User relationship
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    # Session relationship (optional - can be standalone translation)
    session_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("translation_sessions.id"), nullable=True, index=True
    )

    # Gesture relationship
    gesture_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("gestures.id"), nullable=True
    )

    # Translation content
    original_gesture: Mapped[str] = mapped_column(String(200), nullable=False)
    translated_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Recognition metrics
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    duration: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Audio generation
    audio_generated: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    audio_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Technical details
    frame_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    hand_landmarks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamp when gesture was recognized
    timestamp: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )

    # Creation timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    user = relationship("User", back_populates="translations")
    session = relationship("TranslationSession", back_populates="translations")
    gesture = relationship("Gesture", back_populates="translations")

    def __repr__(self) -> str:
        return f"<Translation(id={self.id}, gesture={self.original_gesture}, confidence={self.confidence})>"

    def to_dict(self) -> dict:
        """Convert translation to dictionary representation"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "gesture_id": self.gesture_id,
            "original_gesture": self.original_gesture,
            "translated_text": self.translated_text,
            "confidence": self.confidence,
            "duration": self.duration,
            "audio_generated": self.audio_generated,
            "audio_url": self.audio_url,
            "frame_count": self.frame_count,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def to_history_dict(self) -> dict:
        """Convert translation to history format matching frontend expectations"""
        return {
            "id": self.id,
            "timestamp": self.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            if self.timestamp
            else None,
            "originalGesture": self.original_gesture,
            "translatedText": self.translated_text,
            "confidence": round(self.confidence, 1),
            "duration": f"{self.duration:.1f}s",
            "audioGenerated": self.audio_generated,
            "sessionId": f"sess_{self.session_id:03d}" if self.session_id else None,
        }
