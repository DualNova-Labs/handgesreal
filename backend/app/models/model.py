"""
ML Model Database Models
Defines models for machine learning model management and training jobs
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class MLModel(Base):
    """
    ML Model metadata for storing trained model information

    Attributes:
        id: Primary key
        name: Model name
        model_type: Type of model (CNN, LSTM, Transformer, etc.)
        version: Model version string
        description: Model description
        file_path: Path to saved model file
        accuracy: Model accuracy on test set
        precision_score: Model precision
        recall_score: Model recall
        f1_score: Model F1 score
        num_classes: Number of gesture classes
        input_shape: Expected input shape as JSON
        is_default: Whether this is the default model
        is_active: Whether the model is currently active/usable
        training_samples: Number of samples used for training
        training_time: Time taken to train in seconds
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "ml_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Model identification
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    model_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="CNN"
    )  # CNN, LSTM, Transformer, Hybrid
    version: Mapped[str] = mapped_column(String(50), nullable=False, default="1.0.0")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # File storage
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_size: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )  # Size in bytes

    # Performance metrics
    accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    precision_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    recall_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    f1_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Model architecture info
    num_classes: Mapped[int] = mapped_column(Integer, default=26, nullable=False)
    input_shape: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    architecture: Mapped[Optional[dict]] = mapped_column(
        JSON, nullable=True
    )  # Layer configuration

    # Status flags
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Training info
    training_samples: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    training_time: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False
    )  # seconds
    epochs_trained: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Supported gestures (list of gesture names)
    supported_gestures: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    training_jobs = relationship(
        "TrainingJob", back_populates="model", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<MLModel(id={self.id}, name={self.name}, version={self.version}, accuracy={self.accuracy})>"

    def to_dict(self) -> dict:
        """Convert model to dictionary representation"""
        return {
            "id": self.id,
            "name": self.name,
            "model_type": self.model_type,
            "version": self.version,
            "description": self.description,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "accuracy": self.accuracy,
            "precision_score": self.precision_score,
            "recall_score": self.recall_score,
            "f1_score": self.f1_score,
            "num_classes": self.num_classes,
            "input_shape": self.input_shape,
            "is_default": self.is_default,
            "is_active": self.is_active,
            "training_samples": self.training_samples,
            "training_time": self.training_time,
            "epochs_trained": self.epochs_trained,
            "supported_gestures": self.supported_gestures,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def set_as_default(self) -> None:
        """Mark this model as the default"""
        self.is_default = True

    def update_metrics(
        self,
        accuracy: float,
        precision: float = None,
        recall: float = None,
        f1: float = None,
    ) -> None:
        """Update model performance metrics"""
        self.accuracy = accuracy
        if precision is not None:
            self.precision_score = precision
        if recall is not None:
            self.recall_score = recall
        if f1 is not None:
            self.f1_score = f1


class TrainingJob(Base):
    """
    Training job model for tracking model training progress

    Attributes:
        id: Primary key
        model_id: Foreign key to ML model being trained
        user_id: Foreign key to user who started training
        status: Current status (pending, running, completed, failed, cancelled)
        config: Training configuration as JSON
        current_epoch: Current training epoch
        total_epochs: Total epochs to train
        train_loss: Current training loss
        val_loss: Current validation loss
        train_accuracy: Current training accuracy
        val_accuracy: Current validation accuracy
        learning_rate: Current learning rate
        batch_size: Batch size used
        started_at: When training started
        completed_at: When training completed
        error_message: Error message if training failed
        created_at: Creation timestamp
    """

    __tablename__ = "training_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Relationships
    model_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("ml_models.id"), nullable=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    # Job status
    status: Mapped[str] = mapped_column(
        String(50), default="pending", nullable=False, index=True
    )  # pending, running, completed, failed, cancelled

    # Training configuration
    config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    dataset_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("datasets.id"), nullable=True
    )

    # Progress tracking
    current_epoch: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_epochs: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    progress_percentage: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False
    )

    # Training metrics
    train_loss: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    val_loss: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    train_accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    val_accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Hyperparameters
    learning_rate: Mapped[float] = mapped_column(Float, default=0.001, nullable=False)
    batch_size: Mapped[int] = mapped_column(Integer, default=32, nullable=False)

    # Best metrics achieved
    best_accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    best_epoch: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Timing
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    estimated_time_remaining: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )  # seconds

    # Error handling
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    model = relationship("MLModel", back_populates="training_jobs")
    user = relationship("User", back_populates="training_jobs")
    dataset = relationship("Dataset", back_populates="training_jobs")
    metrics_history = relationship(
        "TrainingMetrics", back_populates="job", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<TrainingJob(id={self.id}, model_id={self.model_id}, status={self.status})>"

    def to_dict(self) -> dict:
        """Convert training job to dictionary representation"""
        return {
            "id": self.id,
            "model_id": self.model_id,
            "user_id": self.user_id,
            "status": self.status,
            "config": self.config,
            "dataset_id": self.dataset_id,
            "current_epoch": self.current_epoch,
            "total_epochs": self.total_epochs,
            "progress_percentage": self.progress_percentage,
            "train_loss": self.train_loss,
            "val_loss": self.val_loss,
            "train_accuracy": self.train_accuracy,
            "val_accuracy": self.val_accuracy,
            "learning_rate": self.learning_rate,
            "batch_size": self.batch_size,
            "best_accuracy": self.best_accuracy,
            "best_epoch": self.best_epoch,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat()
            if self.completed_at
            else None,
            "estimated_time_remaining": self.estimated_time_remaining,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def start(self) -> None:
        """Mark job as started"""
        self.status = "running"
        self.started_at = datetime.utcnow()

    def complete(self) -> None:
        """Mark job as completed"""
        self.status = "completed"
        self.completed_at = datetime.utcnow()
        self.progress_percentage = 100.0

    def fail(self, error_message: str) -> None:
        """Mark job as failed"""
        self.status = "failed"
        self.completed_at = datetime.utcnow()
        self.error_message = error_message

    def cancel(self) -> None:
        """Mark job as cancelled"""
        self.status = "cancelled"
        self.completed_at = datetime.utcnow()

    def update_progress(
        self,
        epoch: int,
        train_loss: float,
        val_loss: float,
        train_acc: float,
        val_acc: float,
    ) -> None:
        """Update training progress"""
        self.current_epoch = epoch
        self.train_loss = train_loss
        self.val_loss = val_loss
        self.train_accuracy = train_acc
        self.val_accuracy = val_acc
        self.progress_percentage = (epoch / self.total_epochs) * 100

        # Update best metrics
        if val_acc > self.best_accuracy:
            self.best_accuracy = val_acc
            self.best_epoch = epoch


class TrainingMetrics(Base):
    """
    Training metrics history for detailed epoch-by-epoch tracking

    Attributes:
        id: Primary key
        job_id: Foreign key to training job
        epoch: Epoch number
        train_loss: Training loss at this epoch
        val_loss: Validation loss at this epoch
        train_accuracy: Training accuracy at this epoch
        val_accuracy: Validation accuracy at this epoch
        learning_rate: Learning rate at this epoch
        timestamp: When this epoch completed
    """

    __tablename__ = "training_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Job relationship
    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("training_jobs.id"), nullable=False, index=True
    )

    # Epoch info
    epoch: Mapped[int] = mapped_column(Integer, nullable=False)

    # Metrics
    train_loss: Mapped[float] = mapped_column(Float, nullable=False)
    val_loss: Mapped[float] = mapped_column(Float, nullable=False)
    train_accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    val_accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    learning_rate: Mapped[float] = mapped_column(Float, nullable=False)

    # Additional metrics
    batch_time: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )  # Average batch time

    # Timestamp
    timestamp: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    job = relationship("TrainingJob", back_populates="metrics_history")

    def __repr__(self) -> str:
        return f"<TrainingMetrics(job_id={self.job_id}, epoch={self.epoch}, val_acc={self.val_accuracy})>"

    def to_dict(self) -> dict:
        """Convert metrics to dictionary representation"""
        return {
            "id": self.id,
            "job_id": self.job_id,
            "epoch": self.epoch,
            "train_loss": self.train_loss,
            "val_loss": self.val_loss,
            "train_accuracy": self.train_accuracy,
            "val_accuracy": self.val_accuracy,
            "learning_rate": self.learning_rate,
            "batch_time": self.batch_time,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
