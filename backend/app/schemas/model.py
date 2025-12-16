"""
Model and Training Pydantic Schemas
Request and response validation schemas for ML model and training-related endpoints
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ModelStatus(str, Enum):
    """Model status types"""

    ACTIVE = "active"
    INACTIVE = "inactive"
    TRAINING = "training"
    DEPRECATED = "deprecated"


class ModelType(str, Enum):
    """ML Model architecture types"""

    CNN = "CNN"
    LSTM = "LSTM"
    TRANSFORMER = "Transformer"
    HYBRID = "Hybrid"
    CUSTOM = "Custom"


class ModelBase(BaseModel):
    """Base model schema with common fields"""

    name: str = Field(..., min_length=1, max_length=200, description="Model name")
    model_type: ModelType = Field(
        default=ModelType.CNN, description="Model architecture type"
    )
    description: Optional[str] = Field(
        None, max_length=1000, description="Model description"
    )
    version: str = Field(default="1.0.0", description="Model version string")


class ModelCreate(ModelBase):
    """Schema for creating a new ML model"""

    num_classes: int = Field(default=26, ge=1, description="Number of gesture classes")
    input_shape: Optional[dict] = Field(None, description="Expected input shape")
    architecture: Optional[dict] = Field(None, description="Layer configuration")
    is_default: bool = Field(default=False, description="Set as default model")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Gesture Recognition v2",
                "model_type": "CNN",
                "description": "Improved CNN model with better accuracy",
                "version": "2.0.0",
                "num_classes": 26,
                "is_default": False,
            }
        }
    )


class ModelUpdate(BaseModel):
    """Schema for updating an ML model"""

    name: Optional[str] = Field(
        None, min_length=1, max_length=200, description="Model name"
    )
    description: Optional[str] = Field(
        None, max_length=1000, description="Model description"
    )
    version: Optional[str] = Field(None, description="Model version")
    is_default: Optional[bool] = Field(None, description="Set as default model")
    is_active: Optional[bool] = Field(None, description="Model active status")


class ModelResponse(BaseModel):
    """Schema for ML model response data"""

    id: int = Field(..., description="Model ID")
    name: str = Field(..., description="Model name")
    model_type: str = Field(..., description="Model architecture type")
    version: str = Field(..., description="Model version")
    description: Optional[str] = Field(None, description="Model description")
    file_path: Optional[str] = Field(None, description="Path to model file")
    file_size: int = Field(default=0, description="Model file size in bytes")
    accuracy: float = Field(default=0.0, description="Model accuracy")
    precision_score: float = Field(default=0.0, description="Model precision")
    recall_score: float = Field(default=0.0, description="Model recall")
    f1_score: float = Field(default=0.0, description="Model F1 score")
    num_classes: int = Field(..., description="Number of gesture classes")
    is_default: bool = Field(..., description="Is default model")
    is_active: bool = Field(..., description="Is model active")
    training_samples: int = Field(default=0, description="Training samples count")
    training_time: float = Field(default=0.0, description="Training time in seconds")
    epochs_trained: int = Field(default=0, description="Epochs trained")
    supported_gestures: Optional[list] = Field(None, description="Supported gestures")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_model(cls, model) -> "ModelResponse":
        """Create response from ORM model"""
        return cls(
            id=model.id,
            name=model.name,
            model_type=model.model_type,
            version=model.version,
            description=model.description,
            file_path=model.file_path,
            file_size=model.file_size,
            accuracy=model.accuracy,
            precision_score=model.precision_score,
            recall_score=model.recall_score,
            f1_score=model.f1_score,
            num_classes=model.num_classes,
            is_default=model.is_default,
            is_active=model.is_active,
            training_samples=model.training_samples,
            training_time=model.training_time,
            epochs_trained=model.epochs_trained,
            supported_gestures=model.supported_gestures,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class ModelListItem(BaseModel):
    """Schema for model list item (matching frontend expectations)"""

    id: int = Field(..., description="Model ID")
    name: str = Field(..., description="Model name")
    type: str = Field(..., description="Model type")
    accuracy: float = Field(..., description="Model accuracy percentage")
    lastTrained: Optional[str] = Field(None, description="Last trained date")
    status: str = Field(..., description="Model status")
    size: str = Field(..., description="Model size formatted")
    gestures: int = Field(..., description="Number of supported gestures")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_model_response(cls, model: ModelResponse) -> "ModelListItem":
        """Create list item from model response"""
        # Format file size
        size = model.file_size
        if size < 1024:
            size_str = f"{size} B"
        elif size < 1024 * 1024:
            size_str = f"{size / 1024:.1f} KB"
        else:
            size_str = f"{size / (1024 * 1024):.1f} MB"

        # Determine status
        if model.is_default:
            status = "active"
        elif model.is_active:
            status = "ready"
        else:
            status = "inactive"

        return cls(
            id=model.id,
            name=model.name,
            type=model.model_type,
            accuracy=model.accuracy,
            lastTrained=model.updated_at.strftime("%Y-%m-%d")
            if model.updated_at
            else None,
            status=status,
            size=size_str,
            gestures=len(model.supported_gestures)
            if model.supported_gestures
            else model.num_classes,
        )


class ModelListResponse(BaseModel):
    """Schema for paginated model list response"""

    models: list[ModelResponse] = Field(..., description="List of models")
    total: int = Field(..., description="Total number of models")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")

    model_config = ConfigDict(from_attributes=True)


class ModelPerformanceMetrics(BaseModel):
    """Schema for model performance metrics"""

    accuracy: float = Field(..., ge=0, le=100, description="Accuracy percentage")
    precision: float = Field(..., ge=0, le=100, description="Precision percentage")
    recall: float = Field(..., ge=0, le=100, description="Recall percentage")
    f1_score: float = Field(..., ge=0, le=100, description="F1 score percentage")
    confusion_matrix: Optional[list[list[int]]] = Field(
        None, description="Confusion matrix"
    )
    class_accuracies: Optional[dict[str, float]] = Field(
        None, description="Per-class accuracy"
    )

    model_config = ConfigDict(from_attributes=True)


class ModelUploadRequest(BaseModel):
    """Schema for model upload request"""

    name: str = Field(..., min_length=1, max_length=200, description="Model name")
    model_type: ModelType = Field(..., description="Model architecture type")
    version: str = Field(default="1.0.0", description="Model version")
    description: Optional[str] = Field(
        None, max_length=1000, description="Model description"
    )
    set_as_default: bool = Field(
        default=False, description="Set as default after upload"
    )

    model_config = ConfigDict(from_attributes=True)


class ModelEvaluationRequest(BaseModel):
    """Schema for model evaluation request"""

    model_id: int = Field(..., description="Model ID to evaluate")
    dataset_id: Optional[int] = Field(None, description="Dataset ID for evaluation")
    test_split: float = Field(
        default=0.2, ge=0.1, le=0.5, description="Test split ratio"
    )

    model_config = ConfigDict(from_attributes=True)


class ModelEvaluationResponse(BaseModel):
    """Schema for model evaluation response"""

    success: bool = Field(..., description="Evaluation success status")
    model_id: int = Field(..., description="Evaluated model ID")
    metrics: ModelPerformanceMetrics = Field(..., description="Performance metrics")
    evaluation_time: float = Field(..., description="Evaluation time in seconds")
    samples_evaluated: int = Field(..., description="Number of samples evaluated")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Evaluation timestamp"
    )

    model_config = ConfigDict(from_attributes=True)


class ModelComparisonRequest(BaseModel):
    """Schema for model comparison request"""

    model_ids: list[int] = Field(
        ..., min_length=2, max_length=5, description="Model IDs to compare"
    )
    dataset_id: Optional[int] = Field(None, description="Dataset for comparison")

    model_config = ConfigDict(from_attributes=True)


class ModelComparisonResponse(BaseModel):
    """Schema for model comparison response"""

    success: bool = Field(..., description="Comparison success status")
    comparisons: list[dict] = Field(..., description="Comparison results")
    best_model_id: int = Field(..., description="ID of the best performing model")
    recommendation: str = Field(..., description="Model recommendation")

    model_config = ConfigDict(from_attributes=True)


class ModelDeployRequest(BaseModel):
    """Schema for model deployment request"""

    model_id: int = Field(..., description="Model ID to deploy")
    set_as_default: bool = Field(default=True, description="Set as default model")
    backup_current: bool = Field(
        default=True, description="Backup current default model"
    )

    model_config = ConfigDict(from_attributes=True)


class ModelDeployResponse(BaseModel):
    """Schema for model deployment response"""

    success: bool = Field(..., description="Deployment success status")
    model_id: int = Field(..., description="Deployed model ID")
    previous_default_id: Optional[int] = Field(
        None, description="Previous default model ID"
    )
    message: str = Field(..., description="Deployment message")
    deployed_at: datetime = Field(
        default_factory=datetime.utcnow, description="Deployment timestamp"
    )

    model_config = ConfigDict(from_attributes=True)
