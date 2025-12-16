"""
Gesture Pydantic Schemas
Request and response validation schemas for gesture-related endpoints
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class GestureDifficulty(str, Enum):
    """Gesture difficulty levels"""

    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"


class GestureUsageFrequency(str, Enum):
    """Gesture usage frequency levels"""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class GestureCategory(BaseModel):
    """Schema for gesture category"""

    id: int = Field(..., description="Category ID")
    name: str = Field(..., description="Category name")
    description: Optional[str] = Field(None, description="Category description")
    icon: Optional[str] = Field(None, description="Category icon/emoji")
    gesture_count: int = Field(default=0, description="Number of gestures in category")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")

    model_config = ConfigDict(from_attributes=True)


class GestureCategoryCreate(BaseModel):
    """Schema for creating a gesture category"""

    name: str = Field(..., min_length=1, max_length=100, description="Category name")
    description: Optional[str] = Field(
        None, max_length=500, description="Category description"
    )
    icon: Optional[str] = Field(None, max_length=50, description="Category icon/emoji")


class GestureBase(BaseModel):
    """Base gesture schema with common fields"""

    name: str = Field(
        ..., min_length=1, max_length=100, description="Gesture name (e.g., Hello)"
    )
    description: Optional[str] = Field(
        None, max_length=1000, description="Gesture description"
    )
    category_id: int = Field(..., description="Category ID for this gesture")
    difficulty: GestureDifficulty = Field(
        default=GestureDifficulty.MEDIUM, description="Gesture difficulty level"
    )
    usage_frequency: GestureUsageFrequency = Field(
        default=GestureUsageFrequency.MEDIUM, description="How often gesture is used"
    )


class GestureCreate(GestureBase):
    """Schema for creating a new gesture"""

    video_url: Optional[str] = Field(
        None, max_length=500, description="URL to demonstration video"
    )
    image_url: Optional[str] = Field(
        None, max_length=500, description="URL to gesture image"
    )
    thumbnail_url: Optional[str] = Field(
        None, max_length=500, description="URL to thumbnail image"
    )
    instructions: Optional[str] = Field(
        None, max_length=2000, description="Step-by-step instructions"
    )
    tips: Optional[str] = Field(
        None, max_length=1000, description="Tips for better recognition"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Hello",
                "description": "Basic greeting gesture - wave hand",
                "category_id": 1,
                "difficulty": "Easy",
                "usage_frequency": "High",
                "instructions": "Extend your arm and wave your hand side to side",
                "tips": "Keep your fingers together for better recognition",
            }
        }
    )


class GestureUpdate(BaseModel):
    """Schema for updating a gesture"""

    name: Optional[str] = Field(
        None, min_length=1, max_length=100, description="Gesture name"
    )
    description: Optional[str] = Field(
        None, max_length=1000, description="Gesture description"
    )
    category_id: Optional[int] = Field(None, description="Category ID")
    difficulty: Optional[GestureDifficulty] = Field(
        None, description="Difficulty level"
    )
    usage_frequency: Optional[GestureUsageFrequency] = Field(
        None, description="Usage frequency"
    )
    video_url: Optional[str] = Field(None, max_length=500, description="Video URL")
    image_url: Optional[str] = Field(None, max_length=500, description="Image URL")
    thumbnail_url: Optional[str] = Field(
        None, max_length=500, description="Thumbnail URL"
    )
    instructions: Optional[str] = Field(
        None, max_length=2000, description="Instructions"
    )
    tips: Optional[str] = Field(None, max_length=1000, description="Tips")
    model_accuracy: Optional[float] = Field(
        None, ge=0, le=100, description="Model accuracy percentage"
    )


class GestureResponse(BaseModel):
    """Schema for gesture response data"""

    id: int = Field(..., description="Gesture ID")
    name: str = Field(..., description="Gesture name")
    description: Optional[str] = Field(None, description="Gesture description")
    category: Optional[str] = Field(None, description="Category name")
    category_id: int = Field(..., description="Category ID")
    difficulty: str = Field(..., description="Difficulty level")
    usage_frequency: str = Field(..., description="Usage frequency")
    video_url: Optional[str] = Field(None, description="Video URL")
    image_url: Optional[str] = Field(None, description="Image URL")
    thumbnail_url: Optional[str] = Field(None, description="Thumbnail URL")
    model_accuracy: float = Field(default=0.0, description="Recognition accuracy")
    instructions: Optional[str] = Field(None, description="Instructions")
    tips: Optional[str] = Field(None, description="Tips")
    recognition_count: int = Field(default=0, description="Times recognized")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_model(cls, gesture) -> "GestureResponse":
        """Create response from ORM model"""
        return cls(
            id=gesture.id,
            name=gesture.name,
            description=gesture.description,
            category=gesture.category.name if gesture.category else None,
            category_id=gesture.category_id,
            difficulty=gesture.difficulty,
            usage_frequency=gesture.usage_frequency,
            video_url=gesture.video_url,
            image_url=gesture.image_url,
            thumbnail_url=gesture.thumbnail_url,
            model_accuracy=gesture.model_accuracy,
            instructions=gesture.instructions,
            tips=gesture.tips,
            recognition_count=gesture.recognition_count,
            created_at=gesture.created_at,
            updated_at=gesture.updated_at,
        )


class GestureListResponse(BaseModel):
    """Schema for paginated gesture list response"""

    gestures: list[GestureResponse] = Field(..., description="List of gestures")
    total: int = Field(..., description="Total number of gestures")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages")
    categories: list[GestureCategory] = Field(
        default=[], description="Available categories"
    )

    model_config = ConfigDict(from_attributes=True)


class GestureLibraryItem(BaseModel):
    """Schema for gesture library display (matching frontend expectations)"""

    id: int = Field(..., description="Gesture ID")
    name: str = Field(..., description="Gesture name")
    category: str = Field(..., description="Category name")
    description: str = Field(..., description="Gesture description")
    difficulty: str = Field(..., description="Difficulty level")
    confidence: float = Field(..., description="Recognition accuracy percentage")
    usage: str = Field(..., description="Usage frequency")
    videoUrl: Optional[str] = Field(None, description="Video URL")

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_gesture_response(cls, gesture: GestureResponse) -> "GestureLibraryItem":
        """Create library item from gesture response"""
        return cls(
            id=gesture.id,
            name=gesture.name,
            category=gesture.category or "Uncategorized",
            description=gesture.description or "",
            difficulty=gesture.difficulty,
            confidence=gesture.model_accuracy,
            usage=gesture.usage_frequency,
            videoUrl=gesture.video_url,
        )


class GestureSearchQuery(BaseModel):
    """Schema for gesture search parameters"""

    query: Optional[str] = Field(None, description="Search query string")
    category: Optional[str] = Field(None, description="Filter by category")
    difficulty: Optional[GestureDifficulty] = Field(
        None, description="Filter by difficulty"
    )
    usage_frequency: Optional[GestureUsageFrequency] = Field(
        None, description="Filter by usage frequency"
    )
    min_accuracy: Optional[float] = Field(
        None, ge=0, le=100, description="Minimum accuracy threshold"
    )
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")
    sort_by: str = Field(default="name", description="Sort field")
    sort_order: str = Field(default="asc", description="Sort order (asc/desc)")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "hello",
                "category": "Greetings",
                "difficulty": "Easy",
                "page": 1,
                "page_size": 20,
            }
        }
    )


class GestureStats(BaseModel):
    """Schema for gesture statistics"""

    total_gestures: int = Field(..., description="Total number of gestures")
    total_categories: int = Field(..., description="Total number of categories")
    avg_accuracy: float = Field(..., description="Average recognition accuracy")
    most_recognized: Optional[str] = Field(
        None, description="Most frequently recognized gesture"
    )
    least_recognized: Optional[str] = Field(
        None, description="Least frequently recognized gesture"
    )
    gestures_by_difficulty: dict = Field(
        default={}, description="Gesture count by difficulty"
    )
    gestures_by_category: dict = Field(
        default={}, description="Gesture count by category"
    )

    model_config = ConfigDict(from_attributes=True)
