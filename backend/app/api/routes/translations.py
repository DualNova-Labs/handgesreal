"""
Translations API Routes
Handles translation history, sessions, and export functionality
"""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.gesture import Gesture
from app.models.translation import Translation, TranslationSession
from app.models.user import User
from app.schemas.translation import (
    TranslationCreate,
    TranslationExportRequest,
    TranslationExportResponse,
    TranslationHistoryItem,
    TranslationListResponse,
    TranslationResponse,
    TranslationSearchQuery,
    TranslationSessionCreate,
    TranslationSessionResponse,
    TranslationStats,
    TranslationUpdate,
)

router = APIRouter()


@router.get("/", response_model=TranslationListResponse)
async def list_translations(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(default=None, description="Search query"),
    session_id: Optional[int] = Query(default=None, description="Filter by session ID"),
    date_from: Optional[datetime] = Query(default=None, description="Filter from date"),
    date_to: Optional[datetime] = Query(default=None, description="Filter to date"),
    min_confidence: Optional[float] = Query(
        default=None, ge=0, le=100, description="Minimum confidence"
    ),
    sort_by: str = Query(default="timestamp", description="Sort field"),
    sort_order: str = Query(default="desc", description="Sort order (asc/desc)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated list of translation history for current user
    """
    # Build base query
    query = select(Translation).where(Translation.user_id == current_user.id)

    # Apply filters
    if search:
        search_term = f"%{search}%"
        query = query.where(
            or_(
                Translation.original_gesture.ilike(search_term),
                Translation.translated_text.ilike(search_term),
            )
        )

    if session_id:
        query = query.where(Translation.session_id == session_id)

    if date_from:
        query = query.where(Translation.timestamp >= date_from)

    if date_to:
        query = query.where(Translation.timestamp <= date_to)

    if min_confidence is not None:
        query = query.where(Translation.confidence >= min_confidence)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(Translation, sort_by, Translation.timestamp)
    if sort_order.lower() == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Execute query
    result = await db.execute(query)
    translations = result.scalars().all()

    # Calculate total pages
    total_pages = (total + page_size - 1) // page_size

    return TranslationListResponse(
        translations=[TranslationHistoryItem.from_translation(t) for t in translations],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/history", response_model=list[TranslationHistoryItem])
async def get_translation_history(
    limit: int = Query(default=50, ge=1, le=200, description="Number of items"),
    filter_type: Optional[str] = Query(
        default=None, description="Filter type: Today, Yesterday, This Week, etc."
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get recent translation history formatted for frontend display
    """
    query = select(Translation).where(Translation.user_id == current_user.id)

    # Apply time-based filters
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    if filter_type == "Today":
        query = query.where(Translation.timestamp >= today_start)
    elif filter_type == "Yesterday":
        yesterday_start = today_start - timedelta(days=1)
        query = query.where(
            and_(
                Translation.timestamp >= yesterday_start,
                Translation.timestamp < today_start,
            )
        )
    elif filter_type == "This Week":
        week_start = today_start - timedelta(days=7)
        query = query.where(Translation.timestamp >= week_start)
    elif filter_type == "High Confidence":
        query = query.where(Translation.confidence >= 90)
    elif filter_type == "Low Confidence":
        query = query.where(Translation.confidence < 90)

    query = query.order_by(Translation.timestamp.desc()).limit(limit)

    result = await db.execute(query)
    translations = result.scalars().all()

    return [TranslationHistoryItem.from_translation(t) for t in translations]


@router.get("/stats", response_model=TranslationStats)
async def get_translation_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get translation statistics for current user
    """
    # Total translations
    total_result = await db.execute(
        select(func.count(Translation.id)).where(Translation.user_id == current_user.id)
    )
    total_translations = total_result.scalar() or 0

    # Total sessions
    sessions_result = await db.execute(
        select(func.count(TranslationSession.id)).where(
            TranslationSession.user_id == current_user.id
        )
    )
    total_sessions = sessions_result.scalar() or 0

    # Average confidence
    avg_confidence_result = await db.execute(
        select(func.avg(Translation.confidence)).where(
            Translation.user_id == current_user.id
        )
    )
    avg_confidence = avg_confidence_result.scalar() or 0.0

    # Total with audio
    audio_result = await db.execute(
        select(func.count(Translation.id)).where(
            and_(
                Translation.user_id == current_user.id,
                Translation.audio_generated == True,
            )
        )
    )
    total_with_audio = audio_result.scalar() or 0

    # Most common gesture
    most_common_result = await db.execute(
        select(Translation.original_gesture, func.count(Translation.id).label("count"))
        .where(Translation.user_id == current_user.id)
        .group_by(Translation.original_gesture)
        .order_by(func.count(Translation.id).desc())
        .limit(1)
    )
    most_common_row = most_common_result.first()
    most_common_gesture = most_common_row[0] if most_common_row else None

    # Average duration
    avg_duration_result = await db.execute(
        select(func.avg(Translation.duration)).where(
            Translation.user_id == current_user.id
        )
    )
    avg_duration = avg_duration_result.scalar() or 0.0

    # Total time saved estimate (assuming 5 seconds saved per translation)
    total_time_saved = total_translations * 5.0

    return TranslationStats(
        total_translations=total_translations,
        total_sessions=total_sessions,
        avg_confidence=round(avg_confidence, 2),
        total_with_audio=total_with_audio,
        most_common_gesture=most_common_gesture,
        avg_duration=round(avg_duration, 3),
        total_time_saved=total_time_saved,
    )


@router.get("/{translation_id}", response_model=TranslationResponse)
async def get_translation(
    translation_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific translation by ID
    """
    result = await db.execute(
        select(Translation).where(
            and_(
                Translation.id == translation_id,
                Translation.user_id == current_user.id,
            )
        )
    )
    translation = result.scalar_one_or_none()

    if not translation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Translation not found",
        )

    return TranslationResponse.from_orm_model(translation)


@router.post(
    "/", response_model=TranslationResponse, status_code=status.HTTP_201_CREATED
)
async def create_translation(
    translation_create: TranslationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new translation record
    """
    # Verify gesture exists if gesture_id provided
    if translation_create.gesture_id:
        gesture_result = await db.execute(
            select(Gesture).where(Gesture.id == translation_create.gesture_id)
        )
        if not gesture_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Gesture not found",
            )

    # Verify session exists if session_id provided
    if translation_create.session_id:
        session_result = await db.execute(
            select(TranslationSession).where(
                and_(
                    TranslationSession.id == translation_create.session_id,
                    TranslationSession.user_id == current_user.id,
                )
            )
        )
        if not session_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Session not found",
            )

    new_translation = Translation(
        user_id=current_user.id,
        session_id=translation_create.session_id,
        gesture_id=translation_create.gesture_id,
        original_gesture=translation_create.original_gesture,
        translated_text=translation_create.translated_text,
        confidence=translation_create.confidence,
        duration=translation_create.duration,
        audio_generated=translation_create.audio_generated,
        audio_url=translation_create.audio_url,
        frame_count=translation_create.frame_count,
        hand_landmarks=translation_create.hand_landmarks,
    )

    db.add(new_translation)
    await db.commit()
    await db.refresh(new_translation)

    return TranslationResponse.from_orm_model(new_translation)


@router.put("/{translation_id}", response_model=TranslationResponse)
async def update_translation(
    translation_id: int,
    translation_update: TranslationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a translation record
    """
    result = await db.execute(
        select(Translation).where(
            and_(
                Translation.id == translation_id,
                Translation.user_id == current_user.id,
            )
        )
    )
    translation = result.scalar_one_or_none()

    if not translation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Translation not found",
        )

    # Update fields
    if translation_update.translated_text is not None:
        translation.translated_text = translation_update.translated_text

    if translation_update.audio_generated is not None:
        translation.audio_generated = translation_update.audio_generated

    if translation_update.audio_url is not None:
        translation.audio_url = translation_update.audio_url

    await db.commit()
    await db.refresh(translation)

    return TranslationResponse.from_orm_model(translation)


@router.delete("/{translation_id}")
async def delete_translation(
    translation_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a translation record
    """
    result = await db.execute(
        select(Translation).where(
            and_(
                Translation.id == translation_id,
                Translation.user_id == current_user.id,
            )
        )
    )
    translation = result.scalar_one_or_none()

    if not translation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Translation not found",
        )

    await db.delete(translation)
    await db.commit()

    return {"success": True, "message": "Translation deleted successfully"}


@router.delete("/")
async def delete_multiple_translations(
    translation_ids: list[int],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete multiple translation records
    """
    result = await db.execute(
        select(Translation).where(
            and_(
                Translation.id.in_(translation_ids),
                Translation.user_id == current_user.id,
            )
        )
    )
    translations = result.scalars().all()

    deleted_count = 0
    for translation in translations:
        await db.delete(translation)
        deleted_count += 1

    await db.commit()

    return {
        "success": True,
        "message": f"{deleted_count} translations deleted successfully",
        "deleted_count": deleted_count,
    }


# Session routes


@router.get("/sessions/", response_model=list[TranslationSessionResponse])
async def list_sessions(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    is_active: Optional[bool] = Query(
        default=None, description="Filter by active status"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get list of translation sessions for current user
    """
    query = (
        select(TranslationSession)
        .options(selectinload(TranslationSession.translations))
        .where(TranslationSession.user_id == current_user.id)
    )

    if is_active is not None:
        query = query.where(TranslationSession.is_active == is_active)

    query = query.order_by(TranslationSession.created_at.desc())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    sessions = result.scalars().all()

    return [TranslationSessionResponse.from_orm_model(s) for s in sessions]


@router.get("/sessions/{session_id}", response_model=TranslationSessionResponse)
async def get_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific translation session by ID
    """
    result = await db.execute(
        select(TranslationSession)
        .options(selectinload(TranslationSession.translations))
        .where(
            and_(
                TranslationSession.id == session_id,
                TranslationSession.user_id == current_user.id,
            )
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    return TranslationSessionResponse.from_orm_model(session)


@router.post(
    "/sessions/",
    response_model=TranslationSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_session(
    session_create: TranslationSessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new translation session
    """
    new_session = TranslationSession(
        user_id=current_user.id,
        session_name=session_create.session_name,
        is_active=True,
    )

    db.add(new_session)
    await db.commit()
    await db.refresh(new_session)

    return TranslationSessionResponse.from_orm_model(new_session)


@router.post("/sessions/{session_id}/end", response_model=TranslationSessionResponse)
async def end_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    End an active translation session
    """
    result = await db.execute(
        select(TranslationSession)
        .options(selectinload(TranslationSession.translations))
        .where(
            and_(
                TranslationSession.id == session_id,
                TranslationSession.user_id == current_user.id,
            )
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    if not session.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Session is already ended",
        )

    # End the session
    session.end_session()
    session.update_statistics()

    await db.commit()
    await db.refresh(session)

    return TranslationSessionResponse.from_orm_model(session)


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a translation session and all its translations
    """
    result = await db.execute(
        select(TranslationSession).where(
            and_(
                TranslationSession.id == session_id,
                TranslationSession.user_id == current_user.id,
            )
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    await db.delete(session)
    await db.commit()

    return {"success": True, "message": "Session deleted successfully"}


# Export routes


@router.post("/export", response_model=TranslationExportResponse)
async def export_translations(
    export_request: TranslationExportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Export translation history to file
    """
    import csv
    import io
    import json as json_lib

    # Build query
    query = select(Translation).where(Translation.user_id == current_user.id)

    if export_request.session_ids:
        query = query.where(Translation.session_id.in_(export_request.session_ids))

    if export_request.date_from:
        query = query.where(Translation.timestamp >= export_request.date_from)

    if export_request.date_to:
        query = query.where(Translation.timestamp <= export_request.date_to)

    query = query.order_by(Translation.timestamp.desc())

    result = await db.execute(query)
    translations = result.scalars().all()

    if not translations:
        return TranslationExportResponse(
            success=False,
            file_url=None,
            total_records=0,
            format=export_request.format,
            message="No translations found to export",
        )

    # Prepare data for export
    export_data = []
    for t in translations:
        item = {
            "id": t.id,
            "timestamp": t.timestamp.isoformat() if t.timestamp else None,
            "original_gesture": t.original_gesture,
            "translated_text": t.translated_text,
            "confidence": t.confidence,
            "duration": t.duration,
            "audio_generated": t.audio_generated,
        }
        if export_request.include_audio_links and t.audio_url:
            item["audio_url"] = t.audio_url
        export_data.append(item)

    # Generate file based on format
    # In production, this would save to cloud storage and return URL
    # For now, we just return success with count

    return TranslationExportResponse(
        success=True,
        file_url=f"/api/translations/export/download/{export_request.format}",
        total_records=len(export_data),
        format=export_request.format,
        message=f"Successfully exported {len(export_data)} translations",
    )


@router.post("/search", response_model=TranslationListResponse)
async def search_translations(
    search_query: TranslationSearchQuery,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Advanced translation search with multiple filters
    """
    query = select(Translation).where(Translation.user_id == current_user.id)

    # Apply search filters
    if search_query.query:
        search_term = f"%{search_query.query}%"
        query = query.where(
            or_(
                Translation.original_gesture.ilike(search_term),
                Translation.translated_text.ilike(search_term),
            )
        )

    if search_query.session_id:
        query = query.where(Translation.session_id == search_query.session_id)

    if search_query.date_from:
        query = query.where(Translation.timestamp >= search_query.date_from)

    if search_query.date_to:
        query = query.where(Translation.timestamp <= search_query.date_to)

    if search_query.min_confidence is not None:
        query = query.where(Translation.confidence >= search_query.min_confidence)

    if search_query.audio_only:
        query = query.where(Translation.audio_generated == True)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(Translation, search_query.sort_by, Translation.timestamp)
    if search_query.sort_order.lower() == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (search_query.page - 1) * search_query.page_size
    query = query.offset(offset).limit(search_query.page_size)

    # Execute query
    result = await db.execute(query)
    translations = result.scalars().all()

    # Calculate total pages
    total_pages = (total + search_query.page_size - 1) // search_query.page_size

    return TranslationListResponse(
        translations=[TranslationHistoryItem.from_translation(t) for t in translations],
        total=total,
        page=search_query.page,
        page_size=search_query.page_size,
        total_pages=total_pages,
    )
