"""
Pydantic schemas for request/response validation
"""

from app.schemas.auth import (
    LoginRequest,
    RefreshTokenRequest,
    SignupRequest,
    Token,
    TokenData,
)
from app.schemas.gesture import (
    GestureBase,
    GestureCategory,
    GestureCreate,
    GestureListResponse,
    GestureResponse,
    GestureUpdate,
)
from app.schemas.model import (
    ModelBase,
    ModelCreate,
    ModelListResponse,
    ModelResponse,
    ModelStatus,
    ModelUpdate,
)
from app.schemas.recognition import (
    FrameData,
    RecognitionRequest,
    RecognitionResponse,
    RecognitionResult,
    WebSocketMessage,
)
from app.schemas.stats import (
    DashboardStats,
    ModelPerformance,
    SystemStatus,
    UsageStats,
)
from app.schemas.training import (
    DatasetInfo,
    TrainingConfig,
    TrainingMetrics,
    TrainingSession,
    TrainingStatus,
)
from app.schemas.translation import (
    TranslationBase,
    TranslationCreate,
    TranslationListResponse,
    TranslationResponse,
    TranslationStats,
)
from app.schemas.user import (
    UserBase,
    UserCreate,
    UserPreferences,
    UserResponse,
    UserUpdate,
)

__all__ = [
    # Gesture schemas
    "GestureBase",
    "GestureCreate",
    "GestureUpdate",
    "GestureResponse",
    "GestureListResponse",
    "GestureCategory",
    # User schemas
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "UserPreferences",
    # Auth schemas
    "Token",
    "TokenData",
    "LoginRequest",
    "SignupRequest",
    "RefreshTokenRequest",
    # Translation schemas
    "TranslationBase",
    "TranslationCreate",
    "TranslationResponse",
    "TranslationListResponse",
    "TranslationStats",
    # Recognition schemas
    "RecognitionRequest",
    "RecognitionResponse",
    "RecognitionResult",
    "FrameData",
    "WebSocketMessage",
    # Model schemas
    "ModelBase",
    "ModelCreate",
    "ModelUpdate",
    "ModelResponse",
    "ModelListResponse",
    "ModelStatus",
    # Training schemas
    "TrainingConfig",
    "TrainingStatus",
    "TrainingMetrics",
    "DatasetInfo",
    "TrainingSession",
    # Stats schemas
    "DashboardStats",
    "SystemStatus",
    "UsageStats",
    "ModelPerformance",
]
