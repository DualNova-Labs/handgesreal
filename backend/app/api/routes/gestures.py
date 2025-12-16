"""
Gestures API Routes
Handles gesture library CRUD operations, categories, and search functionality
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_admin_user, get_current_user
from app.models.gesture import Gesture, GestureCategory
from app.models.user import User
from app.schemas.gesture import (
    GestureCategory as GestureCategorySchema,
)
from app.schemas.gesture import (
    GestureCategoryCreate,
    GestureCreate,
    GestureDifficulty,
    GestureLibraryItem,
    GestureListResponse,
    GestureResponse,
    GestureSearchQuery,
    GestureStats,
    GestureUpdate,
    GestureUsageFrequency,
)

router = APIRouter()


# Category routes


@router.get("/categories", response_model=list[GestureCategorySchema])
async def list_categories(
    db: AsyncSession = Depends(get_db),
):
    """
    Get all gesture categories with gesture counts
    """
    result = await db.execute(
        select(GestureCategory)
        .options(selectinload(GestureCategory.gestures))
        .order_by(GestureCategory.name)
    )
    categories = result.scalars().all()

    return [
        GestureCategorySchema(
            id=cat.id,
            name=cat.name,
            description=cat.description,
            icon=cat.icon,
            gesture_count=len(cat.gestures) if cat.gestures else 0,
            created_at=cat.created_at,
        )
        for cat in categories
    ]


@router.post(
    "/categories",
    response_model=GestureCategorySchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_category(
    category_create: GestureCategoryCreate,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new gesture category (Admin only)
    """
    # Check if category name already exists
    result = await db.execute(
        select(GestureCategory).where(GestureCategory.name == category_create.name)
    )
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category with this name already exists",
        )

    new_category = GestureCategory(
        name=category_create.name,
        description=category_create.description,
        icon=category_create.icon,
    )

    db.add(new_category)
    await db.commit()
    await db.refresh(new_category)

    return GestureCategorySchema(
        id=new_category.id,
        name=new_category.name,
        description=new_category.description,
        icon=new_category.icon,
        gesture_count=0,
        created_at=new_category.created_at,
    )


@router.put("/categories/{category_id}", response_model=GestureCategorySchema)
async def update_category(
    category_id: int,
    category_update: GestureCategoryCreate,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a gesture category (Admin only)
    """
    result = await db.execute(
        select(GestureCategory)
        .options(selectinload(GestureCategory.gestures))
        .where(GestureCategory.id == category_id)
    )
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )

    # Check for name conflict
    if category_update.name != category.name:
        name_check = await db.execute(
            select(GestureCategory).where(GestureCategory.name == category_update.name)
        )
        if name_check.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category with this name already exists",
            )

    category.name = category_update.name
    category.description = category_update.description
    category.icon = category_update.icon

    await db.commit()
    await db.refresh(category)

    return GestureCategorySchema(
        id=category.id,
        name=category.name,
        description=category.description,
        icon=category.icon,
        gesture_count=len(category.gestures) if category.gestures else 0,
        created_at=category.created_at,
    )


@router.delete("/categories/{category_id}")
async def delete_category(
    category_id: int,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a gesture category (Admin only)

    Note: This will fail if there are gestures in this category.
    Move or delete gestures first.
    """
    result = await db.execute(
        select(GestureCategory)
        .options(selectinload(GestureCategory.gestures))
        .where(GestureCategory.id == category_id)
    )
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )

    if category.gestures and len(category.gestures) > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete category with {len(category.gestures)} gestures. Move or delete gestures first.",
        )

    await db.delete(category)
    await db.commit()

    return {"success": True, "message": "Category deleted successfully"}


# Gesture routes


@router.get("/", response_model=GestureListResponse)
async def list_gestures(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(default=None, description="Search query"),
    category: Optional[str] = Query(
        default=None, description="Filter by category name"
    ),
    category_id: Optional[int] = Query(
        default=None, description="Filter by category ID"
    ),
    difficulty: Optional[GestureDifficulty] = Query(
        default=None, description="Filter by difficulty"
    ),
    usage_frequency: Optional[GestureUsageFrequency] = Query(
        default=None, description="Filter by usage frequency"
    ),
    min_accuracy: Optional[float] = Query(
        default=None, ge=0, le=100, description="Minimum accuracy threshold"
    ),
    sort_by: str = Query(default="name", description="Sort field"),
    sort_order: str = Query(default="asc", description="Sort order (asc/desc)"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated list of gestures with filtering and sorting
    """
    # Build base query
    query = select(Gesture).options(selectinload(Gesture.category))

    # Apply filters
    if search:
        search_term = f"%{search}%"
        query = query.where(
            or_(
                Gesture.name.ilike(search_term),
                Gesture.description.ilike(search_term),
            )
        )

    if category:
        query = query.join(GestureCategory).where(GestureCategory.name == category)
    elif category_id:
        query = query.where(Gesture.category_id == category_id)

    if difficulty:
        query = query.where(Gesture.difficulty == difficulty.value)

    if usage_frequency:
        query = query.where(Gesture.usage_frequency == usage_frequency.value)

    if min_accuracy is not None:
        query = query.where(Gesture.model_accuracy >= min_accuracy)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(Gesture, sort_by, Gesture.name)
    if sort_order.lower() == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Execute query
    result = await db.execute(query)
    gestures = result.scalars().all()

    # Get categories for response
    categories_result = await db.execute(
        select(GestureCategory).options(selectinload(GestureCategory.gestures))
    )
    categories = categories_result.scalars().all()

    # Calculate total pages
    total_pages = (total + page_size - 1) // page_size

    return GestureListResponse(
        gestures=[GestureResponse.from_orm_model(g) for g in gestures],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        categories=[
            GestureCategorySchema(
                id=cat.id,
                name=cat.name,
                description=cat.description,
                icon=cat.icon,
                gesture_count=len(cat.gestures) if cat.gestures else 0,
                created_at=cat.created_at,
            )
            for cat in categories
        ],
    )


@router.get("/library", response_model=list[GestureLibraryItem])
async def get_gesture_library(
    search: Optional[str] = Query(default=None, description="Search query"),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get gestures formatted for library display (matching frontend expectations)
    """
    query = select(Gesture).options(selectinload(Gesture.category))

    if search:
        search_term = f"%{search}%"
        query = query.where(
            or_(
                Gesture.name.ilike(search_term),
                Gesture.description.ilike(search_term),
            )
        )

    if category and category != "All":
        query = query.join(GestureCategory).where(GestureCategory.name == category)

    query = query.order_by(Gesture.name)

    result = await db.execute(query)
    gestures = result.scalars().all()

    return [
        GestureLibraryItem(
            id=g.id,
            name=g.name,
            category=g.category.name if g.category else "Uncategorized",
            description=g.description or "",
            difficulty=g.difficulty,
            confidence=g.model_accuracy,
            usage=g.usage_frequency,
            videoUrl=g.video_url,
        )
        for g in gestures
    ]


@router.get("/stats", response_model=GestureStats)
async def get_gesture_stats(
    db: AsyncSession = Depends(get_db),
):
    """
    Get gesture library statistics
    """
    # Total gestures
    total_result = await db.execute(select(func.count(Gesture.id)))
    total_gestures = total_result.scalar() or 0

    # Total categories
    categories_result = await db.execute(select(func.count(GestureCategory.id)))
    total_categories = categories_result.scalar() or 0

    # Average accuracy
    avg_accuracy_result = await db.execute(select(func.avg(Gesture.model_accuracy)))
    avg_accuracy = avg_accuracy_result.scalar() or 0.0

    # Most recognized gesture
    most_recognized_result = await db.execute(
        select(Gesture.name).order_by(Gesture.recognition_count.desc()).limit(1)
    )
    most_recognized = most_recognized_result.scalar()

    # Least recognized gesture
    least_recognized_result = await db.execute(
        select(Gesture.name)
        .where(Gesture.recognition_count > 0)
        .order_by(Gesture.recognition_count.asc())
        .limit(1)
    )
    least_recognized = least_recognized_result.scalar()

    # Gestures by difficulty
    difficulty_result = await db.execute(
        select(Gesture.difficulty, func.count(Gesture.id)).group_by(Gesture.difficulty)
    )
    gestures_by_difficulty = {row[0]: row[1] for row in difficulty_result.all()}

    # Gestures by category
    category_result = await db.execute(
        select(GestureCategory.name, func.count(Gesture.id))
        .join(Gesture, GestureCategory.id == Gesture.category_id)
        .group_by(GestureCategory.name)
    )
    gestures_by_category = {row[0]: row[1] for row in category_result.all()}

    return GestureStats(
        total_gestures=total_gestures,
        total_categories=total_categories,
        avg_accuracy=round(avg_accuracy, 2),
        most_recognized=most_recognized,
        least_recognized=least_recognized,
        gestures_by_difficulty=gestures_by_difficulty,
        gestures_by_category=gestures_by_category,
    )


@router.get("/{gesture_id}", response_model=GestureResponse)
async def get_gesture(
    gesture_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get gesture by ID with full details
    """
    result = await db.execute(
        select(Gesture)
        .options(selectinload(Gesture.category))
        .where(Gesture.id == gesture_id)
    )
    gesture = result.scalar_one_or_none()

    if not gesture:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gesture not found",
        )

    return GestureResponse.from_orm_model(gesture)


@router.post("/", response_model=GestureResponse, status_code=status.HTTP_201_CREATED)
async def create_gesture(
    gesture_create: GestureCreate,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new gesture (Admin only)
    """
    # Check if gesture name already exists
    name_check = await db.execute(
        select(Gesture).where(Gesture.name == gesture_create.name)
    )
    if name_check.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gesture with this name already exists",
        )

    # Verify category exists
    category_check = await db.execute(
        select(GestureCategory).where(GestureCategory.id == gesture_create.category_id)
    )
    if not category_check.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category not found",
        )

    new_gesture = Gesture(
        name=gesture_create.name,
        description=gesture_create.description,
        category_id=gesture_create.category_id,
        difficulty=gesture_create.difficulty.value,
        usage_frequency=gesture_create.usage_frequency.value,
        video_url=gesture_create.video_url,
        image_url=gesture_create.image_url,
        thumbnail_url=gesture_create.thumbnail_url,
        instructions=gesture_create.instructions,
        tips=gesture_create.tips,
        model_accuracy=0.0,
        recognition_count=0,
    )

    db.add(new_gesture)
    await db.commit()
    await db.refresh(new_gesture)

    # Reload with category
    result = await db.execute(
        select(Gesture)
        .options(selectinload(Gesture.category))
        .where(Gesture.id == new_gesture.id)
    )
    gesture = result.scalar_one()

    return GestureResponse.from_orm_model(gesture)


@router.put("/{gesture_id}", response_model=GestureResponse)
async def update_gesture(
    gesture_id: int,
    gesture_update: GestureUpdate,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a gesture (Admin only)
    """
    result = await db.execute(
        select(Gesture)
        .options(selectinload(Gesture.category))
        .where(Gesture.id == gesture_id)
    )
    gesture = result.scalar_one_or_none()

    if not gesture:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gesture not found",
        )

    # Check for name conflict
    if gesture_update.name and gesture_update.name != gesture.name:
        name_check = await db.execute(
            select(Gesture).where(Gesture.name == gesture_update.name)
        )
        if name_check.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Gesture with this name already exists",
            )

    # Update fields
    update_data = gesture_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            if field == "difficulty":
                setattr(
                    gesture, field, value.value if hasattr(value, "value") else value
                )
            elif field == "usage_frequency":
                setattr(
                    gesture, field, value.value if hasattr(value, "value") else value
                )
            else:
                setattr(gesture, field, value)

    gesture.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(gesture)

    return GestureResponse.from_orm_model(gesture)


@router.delete("/{gesture_id}")
async def delete_gesture(
    gesture_id: int,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a gesture (Admin only)
    """
    result = await db.execute(select(Gesture).where(Gesture.id == gesture_id))
    gesture = result.scalar_one_or_none()

    if not gesture:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gesture not found",
        )

    await db.delete(gesture)
    await db.commit()

    return {"success": True, "message": "Gesture deleted successfully"}


@router.post("/{gesture_id}/increment-recognition")
async def increment_gesture_recognition(
    gesture_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Increment the recognition count for a gesture
    Called internally when a gesture is successfully recognized
    """
    result = await db.execute(select(Gesture).where(Gesture.id == gesture_id))
    gesture = result.scalar_one_or_none()

    if not gesture:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gesture not found",
        )

    gesture.recognition_count += 1
    await db.commit()

    return {"success": True, "new_count": gesture.recognition_count}


@router.post("/search", response_model=GestureListResponse)
async def search_gestures(
    search_query: GestureSearchQuery,
    db: AsyncSession = Depends(get_db),
):
    """
    Advanced gesture search with multiple filters
    """
    query = select(Gesture).options(selectinload(Gesture.category))

    # Apply search filters
    if search_query.query:
        search_term = f"%{search_query.query}%"
        query = query.where(
            or_(
                Gesture.name.ilike(search_term),
                Gesture.description.ilike(search_term),
            )
        )

    if search_query.category:
        query = query.join(GestureCategory).where(
            GestureCategory.name == search_query.category
        )

    if search_query.difficulty:
        query = query.where(Gesture.difficulty == search_query.difficulty.value)

    if search_query.usage_frequency:
        query = query.where(
            Gesture.usage_frequency == search_query.usage_frequency.value
        )

    if search_query.min_accuracy is not None:
        query = query.where(Gesture.model_accuracy >= search_query.min_accuracy)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(Gesture, search_query.sort_by, Gesture.name)
    if search_query.sort_order.lower() == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (search_query.page - 1) * search_query.page_size
    query = query.offset(offset).limit(search_query.page_size)

    # Execute query
    result = await db.execute(query)
    gestures = result.scalars().all()

    # Calculate total pages
    total_pages = (total + search_query.page_size - 1) // search_query.page_size

    return GestureListResponse(
        gestures=[GestureResponse.from_orm_model(g) for g in gestures],
        total=total,
        page=search_query.page,
        page_size=search_query.page_size,
        total_pages=total_pages,
        categories=[],
    )
