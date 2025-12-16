"""
Training Pydantic Schemas
Request and response validation schemas for model training-related endpoints
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TrainingStatus(str, Enum):
    """Training job status types"""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class TrainingConfig(BaseModel):
    """Schema for training configuration"""

    model_name: str = Field(
        ..., min_length=1, max_length=200, description="Name for the trained model"
    )
    model_type: str = Field(default="CNN", description="Model architecture type")
    dataset_id: Optional[int] = Field(
        None, description="Dataset ID to use for training"
    )
    epochs: int = Field(
        default=50, ge=1, le=500, description="Number of training epochs"
    )
    batch_size: int = Field(default=32, ge=1, le=256, description="Training batch size")
    learning_rate: float = Field(
        default=0.001, ge=0.00001, le=1.0, description="Initial learning rate"
    )
    validation_split: float = Field(
        default=0.2, ge=0.1, le=0.4, description="Validation data split ratio"
    )
    early_stopping: bool = Field(default=True, description="Enable early stopping")
    early_stopping_patience: int = Field(
        default=10, ge=1, le=50, description="Early stopping patience epochs"
    )
    use_augmentation: bool = Field(default=True, description="Enable data augmentation")
    optimizer: str = Field(
        default="adam", description="Optimizer type (adam, sgd, rmsprop)"
    )
    dropout_rate: float = Field(
        default=0.3, ge=0.0, le=0.8, description="Dropout rate for regularization"
    )
    save_best_only: bool = Field(
        default=True, description="Only save the best model checkpoint"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "model_name": "Gesture Recognition v2",
                "model_type": "CNN",
                "dataset_id": 1,
                "epochs": 50,
                "batch_size": 32,
                "learning_rate": 0.001,
                "validation_split": 0.2,
                "early_stopping": True,
                "early_stopping_patience": 10,
                "use_augmentation": True,
                "optimizer": "adam",
                "dropout_rate": 0.3,
                "save_best_only": True,
            }
        }
    )


class TrainingMetrics(BaseModel):
    """Schema for training metrics at a specific epoch"""

    epoch: int = Field(..., ge=0, description="Current epoch number")
    train_loss: float = Field(..., ge=0, description="Training loss")
    val_loss: float = Field(..., ge=0, description="Validation loss")
    train_accuracy: float = Field(
        ..., ge=0, le=100, description="Training accuracy percentage"
    )
    val_accuracy: float = Field(
        ..., ge=0, le=100, description="Validation accuracy percentage"
    )
    learning_rate: float = Field(..., ge=0, description="Current learning rate")
    batch_time: Optional[float] = Field(
        None, description="Average batch processing time"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Metrics timestamp"
    )

    model_config = ConfigDict(from_attributes=True)


class TrainingProgress(BaseModel):
    """Schema for real-time training progress (matching frontend expectations)"""

    currentEpoch: int = Field(..., description="Current training epoch")
    totalEpochs: int = Field(..., description="Total epochs to train")
    trainLoss: float = Field(..., description="Current training loss")
    valLoss: float = Field(..., description="Current validation loss")
    trainAccuracy: float = Field(..., description="Current training accuracy")
    valAccuracy: float = Field(..., description="Current validation accuracy")
    learningRate: float = Field(..., description="Current learning rate")
    batchSize: int = Field(..., description="Batch size")
    estimatedTimeRemaining: str = Field(..., description="Estimated time remaining")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_job(cls, job) -> "TrainingProgress":
        """Create progress from training job model"""
        # Calculate estimated time remaining
        if job.current_epoch > 0 and job.started_at:
            elapsed = (datetime.utcnow() - job.started_at).total_seconds()
            per_epoch = elapsed / job.current_epoch
            remaining_epochs = job.total_epochs - job.current_epoch
            remaining_seconds = per_epoch * remaining_epochs

            if remaining_seconds > 3600:
                time_str = f"{remaining_seconds / 3600:.1f} hours"
            elif remaining_seconds > 60:
                time_str = f"{remaining_seconds / 60:.0f} min"
            else:
                time_str = f"{remaining_seconds:.0f} sec"
        else:
            time_str = "Calculating..."

        return cls(
            currentEpoch=job.current_epoch,
            totalEpochs=job.total_epochs,
            trainLoss=job.train_loss,
            valLoss=job.val_loss,
            trainAccuracy=job.train_accuracy,
            valAccuracy=job.val_accuracy,
            learningRate=job.learning_rate,
            batchSize=job.batch_size,
            estimatedTimeRemaining=time_str,
        )


class TrainingSession(BaseModel):
    """Schema for training session/job response"""

    id: int = Field(..., description="Training job ID")
    model_id: Optional[int] = Field(None, description="Associated model ID")
    user_id: int = Field(..., description="User who started training")
    status: TrainingStatus = Field(..., description="Current training status")
    config: Optional[dict] = Field(None, description="Training configuration")
    dataset_id: Optional[int] = Field(None, description="Dataset ID used")
    current_epoch: int = Field(default=0, description="Current epoch")
    total_epochs: int = Field(..., description="Total epochs")
    progress_percentage: float = Field(default=0.0, description="Progress percentage")
    train_loss: float = Field(default=0.0, description="Current training loss")
    val_loss: float = Field(default=0.0, description="Current validation loss")
    train_accuracy: float = Field(default=0.0, description="Current training accuracy")
    val_accuracy: float = Field(default=0.0, description="Current validation accuracy")
    best_accuracy: float = Field(
        default=0.0, description="Best validation accuracy achieved"
    )
    best_epoch: int = Field(default=0, description="Epoch with best accuracy")
    learning_rate: float = Field(..., description="Current learning rate")
    batch_size: int = Field(..., description="Batch size")
    started_at: Optional[datetime] = Field(None, description="Training start time")
    completed_at: Optional[datetime] = Field(
        None, description="Training completion time"
    )
    estimated_time_remaining: Optional[float] = Field(
        None, description="Estimated time remaining in seconds"
    )
    error_message: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime = Field(..., description="Job creation timestamp")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_model(cls, job) -> "TrainingSession":
        """Create session from ORM model"""
        return cls(
            id=job.id,
            model_id=job.model_id,
            user_id=job.user_id,
            status=job.status,
            config=job.config,
            dataset_id=job.dataset_id,
            current_epoch=job.current_epoch,
            total_epochs=job.total_epochs,
            progress_percentage=job.progress_percentage,
            train_loss=job.train_loss,
            val_loss=job.val_loss,
            train_accuracy=job.train_accuracy,
            val_accuracy=job.val_accuracy,
            best_accuracy=job.best_accuracy,
            best_epoch=job.best_epoch,
            learning_rate=job.learning_rate,
            batch_size=job.batch_size,
            started_at=job.started_at,
            completed_at=job.completed_at,
            estimated_time_remaining=job.estimated_time_remaining,
            error_message=job.error_message,
            created_at=job.created_at,
        )


class TrainingStartRequest(BaseModel):
    """Schema for starting a new training job"""

    config: TrainingConfig = Field(..., description="Training configuration")

    model_config = ConfigDict(from_attributes=True)


class TrainingStartResponse(BaseModel):
    """Schema for training start response"""

    success: bool = Field(..., description="Whether training started successfully")
    job_id: int = Field(..., description="Training job ID")
    message: str = Field(..., description="Response message")
    estimated_duration: Optional[str] = Field(
        None, description="Estimated training duration"
    )

    model_config = ConfigDict(from_attributes=True)


class TrainingStopRequest(BaseModel):
    """Schema for stopping a training job"""

    job_id: int = Field(..., description="Training job ID to stop")
    save_checkpoint: bool = Field(
        default=True, description="Save current checkpoint before stopping"
    )

    model_config = ConfigDict(from_attributes=True)


class TrainingStopResponse(BaseModel):
    """Schema for training stop response"""

    success: bool = Field(..., description="Whether training stopped successfully")
    job_id: int = Field(..., description="Training job ID")
    final_epoch: int = Field(..., description="Final epoch reached")
    final_accuracy: float = Field(..., description="Final validation accuracy")
    checkpoint_saved: bool = Field(..., description="Whether checkpoint was saved")
    message: str = Field(..., description="Response message")

    model_config = ConfigDict(from_attributes=True)


class DatasetInfo(BaseModel):
    """Schema for dataset information (matching frontend expectations)"""

    id: int = Field(..., description="Dataset ID")
    name: str = Field(..., description="Dataset name")
    samples: int = Field(..., description="Total number of samples")
    gestures: int = Field(..., description="Number of unique gestures")
    quality: str = Field(..., description="Quality score formatted")
    lastUpdated: Optional[str] = Field(None, description="Last update date")
    size: str = Field(..., description="Dataset size formatted")

    model_config = ConfigDict(from_attributes=True)


class DatasetCreateRequest(BaseModel):
    """Schema for creating a new dataset"""

    name: str = Field(..., min_length=1, max_length=200, description="Dataset name")
    description: Optional[str] = Field(
        None, max_length=1000, description="Dataset description"
    )
    is_public: bool = Field(default=False, description="Make dataset public")

    model_config = ConfigDict(from_attributes=True)


class DatasetUploadResponse(BaseModel):
    """Schema for dataset upload response"""

    success: bool = Field(..., description="Upload success status")
    dataset_id: int = Field(..., description="Created dataset ID")
    samples_added: int = Field(..., description="Number of samples added")
    samples_rejected: int = Field(default=0, description="Number of samples rejected")
    message: str = Field(..., description="Response message")

    model_config = ConfigDict(from_attributes=True)


class TrainingHistoryResponse(BaseModel):
    """Schema for training history response"""

    jobs: list[TrainingSession] = Field(..., description="List of training jobs")
    total: int = Field(..., description="Total number of jobs")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages")

    model_config = ConfigDict(from_attributes=True)


class TrainingMetricsHistory(BaseModel):
    """Schema for complete training metrics history"""

    job_id: int = Field(..., description="Training job ID")
    epochs: list[TrainingMetrics] = Field(..., description="Metrics for each epoch")
    summary: dict = Field(..., description="Training summary statistics")

    model_config = ConfigDict(from_attributes=True)


class AugmentationConfig(BaseModel):
    """Schema for data augmentation configuration"""

    rotation_range: float = Field(
        default=15.0, ge=0, le=180, description="Random rotation range in degrees"
    )
    width_shift_range: float = Field(
        default=0.1, ge=0, le=0.5, description="Width shift range"
    )
    height_shift_range: float = Field(
        default=0.1, ge=0, le=0.5, description="Height shift range"
    )
    zoom_range: float = Field(default=0.1, ge=0, le=0.5, description="Zoom range")
    horizontal_flip: bool = Field(default=False, description="Enable horizontal flip")
    brightness_range: Optional[tuple[float, float]] = Field(
        None, description="Brightness adjustment range"
    )
    noise_factor: float = Field(
        default=0.0, ge=0, le=0.5, description="Gaussian noise factor"
    )

    model_config = ConfigDict(from_attributes=True)


class TrainingCallback(BaseModel):
    """Schema for training callback configuration"""

    callback_type: str = Field(..., description="Callback type")
    config: dict = Field(default={}, description="Callback configuration")
    enabled: bool = Field(default=True, description="Whether callback is enabled")

    model_config = ConfigDict(from_attributes=True)


class AdvancedTrainingConfig(TrainingConfig):
    """Extended training configuration with advanced options"""

    augmentation: Optional[AugmentationConfig] = Field(
        None, description="Data augmentation configuration"
    )
    callbacks: list[TrainingCallback] = Field(
        default=[], description="Training callbacks"
    )
    mixed_precision: bool = Field(
        default=False, description="Enable mixed precision training"
    )
    gradient_accumulation_steps: int = Field(
        default=1, ge=1, le=16, description="Gradient accumulation steps"
    )
    warmup_epochs: int = Field(
        default=0, ge=0, le=20, description="Learning rate warmup epochs"
    )
    label_smoothing: float = Field(
        default=0.0, ge=0, le=0.3, description="Label smoothing factor"
    )
    class_weights: Optional[dict[str, float]] = Field(
        None, description="Class weights for imbalanced data"
    )

    model_config = ConfigDict(from_attributes=True)
