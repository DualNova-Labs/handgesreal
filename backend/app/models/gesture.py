"""
Gesture Database Models
Defines models for gesture categories and individual gestures
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class GestureCategory(Base):
    """
    Category model for organizing gestures into groups

    Attributes:
        id: Primary key
        name: Category name (e.g., Greetings, Alphabet)
        description: Category description
        icon: Emoji or icon identifier
        created_at: Creation timestamp
    """

    __tablename__ = "gesture_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    icon: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    gestures = relationship(
        "Gesture", back_populates="category", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<GestureCategory(id={self.id}, name={self.name})>"

    def to_dict(self) -> dict:
        """Convert category to dictionary representation"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "icon": self.icon,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "gesture_count": len(self.gestures) if self.gestures else 0,
        }


class Gesture(Base):
    """
    Gesture model for storing sign language gesture information

    Attributes:
        id: Primary key
        name: Gesture name (e.g., Hello, Thank You)
        description: Detailed description of the gesture
        category_id: Foreign key to gesture category
        difficulty: Difficulty level (Easy, Medium, Hard)
        usage_frequency: How often the gesture is used (Low, Medium, High)
        video_url: URL to demonstration video
        image_url: URL to gesture image
        landmark_data: JSON path to hand landmark data
        model_accuracy: Current recognition accuracy percentage
        instructions: Step-by-step instructions for performing the gesture
        tips: Tips for better recognition
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "gestures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Category relationship
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gesture_categories.id"), nullable=False
    )

    # Gesture metadata
    difficulty: Mapped[str] = mapped_column(
        String(20), default="Medium", nullable=False
    )  # Easy, Medium, Hard
    usage_frequency: Mapped[str] = mapped_column(
        String(20), default="Medium", nullable=False
    )  # Low, Medium, High

    # Media URLs
    video_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    thumbnail_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # ML-related data
    landmark_data_path: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True
    )
    model_accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Learning content
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tips: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Statistics
    recognition_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    category = relationship("GestureCategory", back_populates="gestures")
    translations = relationship(
        "Translation", back_populates="gesture", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return (
            f"<Gesture(id={self.id}, name={self.name}, category_id={self.category_id})>"
        )

    def to_dict(self) -> dict:
        """Convert gesture to dictionary representation"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.name if self.category else None,
            "category_id": self.category_id,
            "difficulty": self.difficulty,
            "usage_frequency": self.usage_frequency,
            "video_url": self.video_url,
            "image_url": self.image_url,
            "thumbnail_url": self.thumbnail_url,
            "model_accuracy": self.model_accuracy,
            "instructions": self.instructions,
            "tips": self.tips,
            "recognition_count": self.recognition_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def increment_recognition_count(self) -> None:
        """Increment the recognition counter"""
        self.recognition_count += 1

    def update_accuracy(self, new_accuracy: float) -> None:
        """Update the model accuracy for this gesture"""
        self.model_accuracy = new_accuracy
