"""
Models API Routes
Handles ML model management, deployment, and evaluation
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_admin_user, get_current_user
from app.models.model import MLModel, TrainingJob
from app.models.user import User
from app.schemas.model import (
    ModelBase,
    ModelComparisonRequest,
    ModelComparisonResponse,
    ModelCreate,
    ModelDeployRequest,
    ModelDeployResponse,
    ModelEvaluationRequest,
    ModelEvaluationResponse,
    ModelListItem,
    ModelListResponse,
    ModelPerformanceMetrics,
    ModelResponse,
    ModelStatus,
    ModelUpdate,
    ModelUploadRequest,
)

router = APIRouter()


@router.get("/", response_model=ModelListResponse)
async def list_models(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    model_type: Optional[str] = Query(default=None, description="Filter by model type"),
    is_active: Optional[bool] = Query(
        default=None, description="Filter by active status"
    ),
    sort_by: str = Query(default="created_at", description="Sort field"),
    sort_order: str = Query(default="desc", description="Sort order (asc/desc)"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated list of ML models
    """
    # Build query
    query = select(MLModel)

    # Apply filters
    if model_type:
        query = query.where(MLModel.model_type == model_type)

    if is_active is not None:
        query = query.where(MLModel.is_active == is_active)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(MLModel, sort_by, MLModel.created_at)
    if sort_order.lower() == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Execute query
    result = await db.execute(query)
    models = result.scalars().all()

    # Calculate total pages
    total_pages = (total + page_size - 1) // page_size

    return ModelListResponse(
        models=[ModelResponse.from_orm_model(m) for m in models],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/list", response_model=list[ModelListItem])
async def get_model_list(
    db: AsyncSession = Depends(get_db),
):
    """
    Get models formatted for frontend list display
    """
    result = await db.execute(
        select(MLModel)
        .where(MLModel.is_active == True)
        .order_by(MLModel.created_at.desc())
    )
    models = result.scalars().all()

    items = []
    for model in models:
        response = ModelResponse.from_orm_model(model)
        items.append(ModelListItem.from_model_response(response))

    return items


@router.get("/default", response_model=ModelResponse)
async def get_default_model(
    db: AsyncSession = Depends(get_db),
):
    """
    Get the current default model
    """
    result = await db.execute(select(MLModel).where(MLModel.is_default == True))
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No default model found",
        )

    return ModelResponse.from_orm_model(model)


@router.get("/{model_id}", response_model=ModelResponse)
async def get_model(
    model_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get model by ID with full details
    """
    result = await db.execute(select(MLModel).where(MLModel.id == model_id))
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found",
        )

    return ModelResponse.from_orm_model(model)


@router.post("/", response_model=ModelResponse, status_code=status.HTTP_201_CREATED)
async def create_model(
    model_create: ModelCreate,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new model record (Admin only)
    """
    # Check for name conflict
    name_check = await db.execute(
        select(MLModel).where(MLModel.name == model_create.name)
    )
    if name_check.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Model with this name already exists",
        )

    new_model = MLModel(
        name=model_create.name,
        model_type=model_create.model_type.value,
        version=model_create.version,
        description=model_create.description,
        num_classes=model_create.num_classes,
        input_shape=model_create.input_shape,
        architecture=model_create.architecture,
        is_default=model_create.is_default,
        is_active=True,
    )

    # If setting as default, unset other defaults
    if model_create.is_default:
        await db.execute(select(MLModel).where(MLModel.is_default == True))
        existing_defaults = await db.execute(
            select(MLModel).where(MLModel.is_default == True)
        )
        for existing in existing_defaults.scalars().all():
            existing.is_default = False

    db.add(new_model)
    await db.commit()
    await db.refresh(new_model)

    return ModelResponse.from_orm_model(new_model)


@router.put("/{model_id}", response_model=ModelResponse)
async def update_model(
    model_id: int,
    model_update: ModelUpdate,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a model (Admin only)
    """
    result = await db.execute(select(MLModel).where(MLModel.id == model_id))
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found",
        )

    # Update fields
    if model_update.name is not None:
        # Check for name conflict
        if model_update.name != model.name:
            name_check = await db.execute(
                select(MLModel).where(MLModel.name == model_update.name)
            )
            if name_check.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Model with this name already exists",
                )
        model.name = model_update.name

    if model_update.description is not None:
        model.description = model_update.description

    if model_update.version is not None:
        model.version = model_update.version

    if model_update.is_active is not None:
        model.is_active = model_update.is_active

    if model_update.is_default is not None:
        if model_update.is_default:
            # Unset other defaults
            existing_defaults = await db.execute(
                select(MLModel).where(MLModel.is_default == True)
            )
            for existing in existing_defaults.scalars().all():
                existing.is_default = False
        model.is_default = model_update.is_default

    model.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(model)

    return ModelResponse.from_orm_model(model)


@router.delete("/{model_id}")
async def delete_model(
    model_id: int,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a model (Admin only)
    """
    result = await db.execute(select(MLModel).where(MLModel.id == model_id))
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found",
        )

    if model.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete the default model. Set another model as default first.",
        )

    await db.delete(model)
    await db.commit()

    return {"success": True, "message": "Model deleted successfully"}


@router.post("/{model_id}/deploy", response_model=ModelDeployResponse)
async def deploy_model(
    model_id: int,
    deploy_request: ModelDeployRequest,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Deploy a model as the default (Admin only)
    """
    result = await db.execute(select(MLModel).where(MLModel.id == model_id))
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found",
        )

    if not model.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deploy an inactive model",
        )

    previous_default_id = None

    if deploy_request.set_as_default:
        # Get current default
        current_default_result = await db.execute(
            select(MLModel).where(MLModel.is_default == True)
        )
        current_default = current_default_result.scalar_one_or_none()

        if current_default and current_default.id != model_id:
            previous_default_id = current_default.id
            current_default.is_default = False

        model.is_default = True

    model.updated_at = datetime.utcnow()

    await db.commit()

    return ModelDeployResponse(
        success=True,
        model_id=model_id,
        previous_default_id=previous_default_id,
        message=f"Model '{model.name}' deployed successfully",
    )


@router.post("/{model_id}/evaluate", response_model=ModelEvaluationResponse)
async def evaluate_model(
    model_id: int,
    eval_request: ModelEvaluationRequest,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Evaluate a model's performance (Admin only)

    In production, this would run actual model evaluation on a test dataset.
    For now, it returns the stored metrics.
    """
    result = await db.execute(select(MLModel).where(MLModel.id == model_id))
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found",
        )

    # In production, this would run actual evaluation
    # For now, return stored metrics
    metrics = ModelPerformanceMetrics(
        accuracy=model.accuracy,
        precision=model.precision_score,
        recall=model.recall_score,
        f1_score=model.f1_score,
        confusion_matrix=None,
        class_accuracies=None,
    )

    return ModelEvaluationResponse(
        success=True,
        model_id=model_id,
        metrics=metrics,
        evaluation_time=0.0,
        samples_evaluated=model.training_samples,
    )


@router.post("/compare", response_model=ModelComparisonResponse)
async def compare_models(
    comparison_request: ModelComparisonRequest,
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Compare multiple models (Admin only)
    """
    result = await db.execute(
        select(MLModel).where(MLModel.id.in_(comparison_request.model_ids))
    )
    models = result.scalars().all()

    if len(models) != len(comparison_request.model_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more models not found",
        )

    comparisons = []
    best_model = None
    best_accuracy = 0

    for model in models:
        comparison = {
            "id": model.id,
            "name": model.name,
            "accuracy": model.accuracy,
            "precision": model.precision_score,
            "recall": model.recall_score,
            "f1_score": model.f1_score,
            "training_samples": model.training_samples,
            "training_time": model.training_time,
        }
        comparisons.append(comparison)

        if model.accuracy > best_accuracy:
            best_accuracy = model.accuracy
            best_model = model

    recommendation = (
        f"Model '{best_model.name}' has the highest accuracy at {best_accuracy:.2f}%"
    )

    return ModelComparisonResponse(
        success=True,
        comparisons=comparisons,
        best_model_id=best_model.id if best_model else comparison_request.model_ids[0],
        recommendation=recommendation,
    )


@router.post("/upload")
async def upload_model(
    file: UploadFile = File(...),
    name: str = Query(..., description="Model name"),
    model_type: str = Query(default="CNN", description="Model type"),
    version: str = Query(default="1.0.0", description="Model version"),
    description: Optional[str] = Query(default=None, description="Model description"),
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a trained model file (Admin only)
    """
    import os

    # Validate file extension
    allowed_extensions = [".h5", ".keras", ".pb", ".pt", ".pth", ".onnx"]
    file_ext = os.path.splitext(file.filename)[1].lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}",
        )

    # Check for name conflict
    name_check = await db.execute(select(MLModel).where(MLModel.name == name))
    if name_check.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Model with this name already exists",
        )

    # Save file
    file_content = await file.read()
    file_size = len(file_content)

    # Create model directory if it doesn't exist
    os.makedirs(settings.MODEL_DIR, exist_ok=True)

    # Save file with unique name
    file_name = f"{name.replace(' ', '_')}_{version}{file_ext}"
    file_path = os.path.join(settings.MODEL_DIR, file_name)

    with open(file_path, "wb") as f:
        f.write(file_content)

    # Create model record
    new_model = MLModel(
        name=name,
        model_type=model_type,
        version=version,
        description=description,
        file_path=file_path,
        file_size=file_size,
        is_active=True,
        is_default=False,
    )

    db.add(new_model)
    await db.commit()
    await db.refresh(new_model)

    return {
        "success": True,
        "model_id": new_model.id,
        "file_path": file_path,
        "file_size": file_size,
        "message": f"Model '{name}' uploaded successfully",
    }


@router.get("/{model_id}/metrics", response_model=ModelPerformanceMetrics)
async def get_model_metrics(
    model_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get performance metrics for a specific model
    """
    result = await db.execute(select(MLModel).where(MLModel.id == model_id))
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found",
        )

    return ModelPerformanceMetrics(
        accuracy=model.accuracy,
        precision=model.precision_score,
        recall=model.recall_score,
        f1_score=model.f1_score,
        confusion_matrix=None,
        class_accuracies=None,
    )
