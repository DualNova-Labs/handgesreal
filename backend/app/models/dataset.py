"""
Dataset Database Models
Defines models for training datasets and sample management
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Dataset(Base):
    """
    Dataset model for storing training dataset metadata

    Attributes:
        id: Primary key
        name: Dataset name
        description: Dataset description
        total_samples: Total number of samples in dataset
        num_gestures: Number of unique gestures covered
        quality_score: Overall quality score (0-100)
        file_path: Path to dataset files
        is_public: Whether dataset is publicly available
        is_active: Whether dataset is usable
        created_by: User who created the dataset
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Dataset identification
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Statistics
    total_samples: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    num_gestures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # File storage
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_size: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )  # Size in bytes

    # Status flags
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Metadata
    gesture_distribution: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    preprocessing_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    statistics: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Creator
    created_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relationships
    samples = relationship(
        "DatasetSample", back_populates="dataset", cascade="all, delete-orphan"
    )
    training_jobs = relationship("TrainingJob", back_populates="dataset")

    def __repr__(self) -> str:
        return (
            f"<Dataset(id={self.id}, name={self.name}, samples={self.total_samples})>"
        )

    def to_dict(self) -> dict:
        """Convert dataset to dictionary representation"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "total_samples": self.total_samples,
            "num_gestures": self.num_gestures,
            "quality_score": self.quality_score,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "is_public": self.is_public,
            "is_active": self.is_active,
            "is_processed": self.is_processed,
            "gesture_distribution": self.gesture_distribution,
            "statistics": self.statistics,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_used_at": self.last_used_at.isoformat()
            if self.last_used_at
            else None,
        }

    def to_info_dict(self) -> dict:
        """Convert to format matching frontend DatasetInfo expectations"""
        return {
            "id": self.id,
            "name": self.name,
            "samples": self.total_samples,
            "gestures": self.num_gestures,
            "quality": f"{self.quality_score:.0f}%",
            "lastUpdated": self.updated_at.strftime("%Y-%m-%d")
            if self.updated_at
            else None,
            "size": self._format_file_size(),
        }

    def _format_file_size(self) -> str:
        """Format file size to human-readable string"""
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        elif self.file_size < 1024 * 1024 * 1024:
            return f"{self.file_size / (1024 * 1024):.1f} MB"
        else:
            return f"{self.file_size / (1024 * 1024 * 1024):.2f} GB"

    def update_statistics(self) -> None:
        """Update dataset statistics based on samples"""
        if self.samples:
            self.total_samples = len(self.samples)
            unique_gestures = set(s.gesture_label for s in self.samples)
            self.num_gestures = len(unique_gestures)

            # Calculate quality score based on samples
            if self.total_samples > 0:
                valid_samples = sum(1 for s in self.samples if s.is_valid)
                self.quality_score = (valid_samples / self.total_samples) * 100

    def mark_as_used(self) -> None:
        """Update last used timestamp"""
        self.last_used_at = datetime.utcnow()


class DatasetSample(Base):
    """
    Dataset sample model for individual training samples

    Attributes:
        id: Primary key
        dataset_id: Foreign key to parent dataset
        gesture_label: Label/name of the gesture
        file_path: Path to sample file (image/video/landmark data)
        landmark_data: Hand landmark coordinates as JSON
        sample_metadata: Additional sample metadata
        is_valid: Whether sample passed validation
        quality_score: Individual sample quality (0-100)
        created_at: Creation timestamp
    """

    __tablename__ = "dataset_samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Dataset relationship
    dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("datasets.id"), nullable=False, index=True
    )

    # Sample content
    gesture_label: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Landmark data - 21 hand points with x, y, z coordinates
    landmark_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Normalized landmark data for model input
    normalized_landmarks: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Sample metadata
    sample_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    source: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )  # webcam, upload, external

    # Quality metrics
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    validation_errors: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Image/video properties
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    frame_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Hand detection info
    hand_detected: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    hand_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    handedness: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True
    )  # Left, Right

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    dataset = relationship("Dataset", back_populates="samples")

    def __repr__(self) -> str:
        return f"<DatasetSample(id={self.id}, gesture={self.gesture_label}, valid={self.is_valid})>"

    def to_dict(self) -> dict:
        """Convert sample to dictionary representation"""
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "gesture_label": self.gesture_label,
            "file_path": self.file_path,
            "landmark_data": self.landmark_data,
            "sample_metadata": self.sample_metadata,
            "source": self.source,
            "is_valid": self.is_valid,
            "quality_score": self.quality_score,
            "validation_errors": self.validation_errors,
            "width": self.width,
            "height": self.height,
            "frame_count": self.frame_count,
            "hand_detected": self.hand_detected,
            "hand_confidence": self.hand_confidence,
            "handedness": self.handedness,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def validate(self) -> bool:
        """
        Validate the sample data
        Returns True if valid, False otherwise
        """
        errors = []

        # Check if landmark data exists
        if not self.landmark_data and not self.file_path:
            errors.append("Sample must have either landmark data or a file path")

        # Validate landmark data structure
        if self.landmark_data:
            if not isinstance(self.landmark_data, dict):
                errors.append("Landmark data must be a dictionary")
            elif "landmarks" in self.landmark_data:
                landmarks = self.landmark_data["landmarks"]
                if not isinstance(landmarks, list) or len(landmarks) != 21:
                    errors.append("Landmark data must contain exactly 21 hand points")

        # Check hand detection
        if not self.hand_detected:
            errors.append("No hand detected in sample")

        # Update validation status
        self.validation_errors = errors if errors else None
        self.is_valid = len(errors) == 0

        return self.is_valid

    def get_normalized_landmarks(self) -> Optional[list]:
        """
        Get normalized landmark coordinates for model input
        Returns flattened array of [x, y, z] * 21 points = 63 values
        """
        if self.normalized_landmarks:
            return self.normalized_landmarks

        if not self.landmark_data or "landmarks" not in self.landmark_data:
            return None

        landmarks = self.landmark_data["landmarks"]

        # Normalize landmarks relative to wrist (point 0)
        if len(landmarks) != 21:
            return None

        wrist = landmarks[0]
        normalized = []

        for point in landmarks:
            normalized.extend(
                [
                    point.get("x", 0) - wrist.get("x", 0),
                    point.get("y", 0) - wrist.get("y", 0),
                    point.get("z", 0) - wrist.get("z", 0),
                ]
            )

        self.normalized_landmarks = normalized
        return normalized
