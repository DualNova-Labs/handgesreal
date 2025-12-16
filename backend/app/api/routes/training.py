"""
Training API Routes
Handles model training operations, dataset management, and training job monitoring
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_admin_user, get_current_user
from app.models.dataset import Dataset, DatasetSample
from app.models.model import MLModel, TrainingJob, TrainingMetrics
from app.models.user import User
from app.schemas.training import (
    AdvancedTrainingConfig,
    DatasetCreateRequest,
    DatasetInfo,
    DatasetUploadResponse,
    TrainingConfig,
    TrainingHistoryResponse,
    TrainingMetricsHistory,
    TrainingProgress,
    TrainingSession,
    TrainingStartRequest,
    TrainingStartResponse,
    TrainingStatus,
    TrainingStopRequest,
    TrainingStopResponse,
)
from app.schemas.training import (
    TrainingMetrics as TrainingMetricsSchema,
)

router = APIRouter()


# Training Job Routes


@router.get("/jobs", response_model=TrainingHistoryResponse)
async def list_training_jobs(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    status_filter: Optional[TrainingStatus] = Query(
        default=None, description="Filter by status"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated list of training jobs for current user
    """
    query = select(TrainingJob).where(TrainingJob.user_id == current_user.id)

    if status_filter:
        query = query.where(TrainingJob.status == status_filter.value)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination and sorting
    offset = (page - 1) * page_size
    query = (
        query.order_by(TrainingJob.created_at.desc()).offset(offset).limit(page_size)
    )

    result = await db.execute(query)
    jobs = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return TrainingHistoryResponse(
        jobs=[TrainingSession.from_orm_model(job) for job in jobs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/jobs/{job_id}", response_model=TrainingSession)
async def get_training_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get details of a specific training job
    """
    result = await db.execute(
        select(TrainingJob).where(
            and_(
                TrainingJob.id == job_id,
                TrainingJob.user_id == current_user.id,
            )
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found",
        )

    return TrainingSession.from_orm_model(job)


@router.get("/jobs/{job_id}/progress", response_model=TrainingProgress)
async def get_training_progress(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get real-time training progress for a job
    """
    result = await db.execute(
        select(TrainingJob).where(
            and_(
                TrainingJob.id == job_id,
                TrainingJob.user_id == current_user.id,
            )
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found",
        )

    return TrainingProgress.from_job(job)


@router.get("/jobs/{job_id}/metrics", response_model=TrainingMetricsHistory)
async def get_training_metrics_history(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get complete metrics history for a training job
    """
    result = await db.execute(
        select(TrainingJob)
        .options(selectinload(TrainingJob.metrics_history))
        .where(
            and_(
                TrainingJob.id == job_id,
                TrainingJob.user_id == current_user.id,
            )
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found",
        )

    metrics_list = [
        TrainingMetricsSchema(
            epoch=m.epoch,
            train_loss=m.train_loss,
            val_loss=m.val_loss,
            train_accuracy=m.train_accuracy,
            val_accuracy=m.val_accuracy,
            learning_rate=m.learning_rate,
            batch_time=m.batch_time,
            timestamp=m.timestamp,
        )
        for m in sorted(job.metrics_history, key=lambda x: x.epoch)
    ]

    summary = {
        "total_epochs": job.current_epoch,
        "best_accuracy": job.best_accuracy,
        "best_epoch": job.best_epoch,
        "final_train_loss": job.train_loss,
        "final_val_loss": job.val_loss,
        "training_time": (
            (job.completed_at - job.started_at).total_seconds()
            if job.completed_at and job.started_at
            else 0
        ),
    }

    return TrainingMetricsHistory(
        job_id=job_id,
        epochs=metrics_list,
        summary=summary,
    )


@router.post("/start", response_model=TrainingStartResponse)
async def start_training(
    training_request: TrainingStartRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Start a new training job

    This creates a training job record. In production, this would
    trigger an async background task to actually train the model.
    """
    config = training_request.config

    # Verify dataset exists if specified
    if config.dataset_id:
        dataset_result = await db.execute(
            select(Dataset).where(Dataset.id == config.dataset_id)
        )
        dataset = dataset_result.scalar_one_or_none()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Dataset not found",
            )

    # Create training job
    job = TrainingJob(
        user_id=current_user.id,
        status="pending",
        config=config.model_dump(),
        dataset_id=config.dataset_id,
        total_epochs=config.epochs,
        learning_rate=config.learning_rate,
        batch_size=config.batch_size,
    )

    db.add(job)
    await db.commit()
    await db.refresh(job)

    # In production, this would trigger an async training task
    # For example: celery_app.send_task('train_model', args=[job.id])

    # Simulate starting the job
    job.status = "running"
    job.started_at = datetime.utcnow()
    await db.commit()

    # Estimate training duration (demo value)
    estimated_duration = f"{config.epochs * 2} minutes"

    return TrainingStartResponse(
        success=True,
        job_id=job.id,
        message=f"Training job started for model '{config.model_name}'",
        estimated_duration=estimated_duration,
    )


@router.post("/stop", response_model=TrainingStopResponse)
async def stop_training(
    stop_request: TrainingStopRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Stop a running training job
    """
    result = await db.execute(
        select(TrainingJob).where(
            and_(
                TrainingJob.id == stop_request.job_id,
                TrainingJob.user_id == current_user.id,
            )
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found",
        )

    if job.status not in ["pending", "running"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot stop job with status '{job.status}'",
        )

    # Stop the job
    job.status = "cancelled"
    job.completed_at = datetime.utcnow()

    # In production, this would also cancel the async task
    # For example: celery_app.control.revoke(job.task_id, terminate=True)

    await db.commit()

    return TrainingStopResponse(
        success=True,
        job_id=job.id,
        final_epoch=job.current_epoch,
        final_accuracy=job.val_accuracy,
        checkpoint_saved=stop_request.save_checkpoint,
        message="Training job stopped successfully",
    )


@router.post("/jobs/{job_id}/pause")
async def pause_training(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Pause a running training job
    """
    result = await db.execute(
        select(TrainingJob).where(
            and_(
                TrainingJob.id == job_id,
                TrainingJob.user_id == current_user.id,
            )
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found",
        )

    if job.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only pause running jobs",
        )

    job.status = "paused"
    await db.commit()

    return {"success": True, "message": "Training job paused"}


@router.post("/jobs/{job_id}/resume")
async def resume_training(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Resume a paused training job
    """
    result = await db.execute(
        select(TrainingJob).where(
            and_(
                TrainingJob.id == job_id,
                TrainingJob.user_id == current_user.id,
            )
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found",
        )

    if job.status != "paused":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only resume paused jobs",
        )

    job.status = "running"
    await db.commit()

    return {"success": True, "message": "Training job resumed"}


@router.delete("/jobs/{job_id}")
async def delete_training_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a training job
    """
    result = await db.execute(
        select(TrainingJob).where(
            and_(
                TrainingJob.id == job_id,
                TrainingJob.user_id == current_user.id,
            )
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found",
        )

    if job.status == "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete a running job. Stop it first.",
        )

    await db.delete(job)
    await db.commit()

    return {"success": True, "message": "Training job deleted"}


# Dataset Routes


@router.get("/datasets", response_model=list[DatasetInfo])
async def list_datasets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get list of available datasets
    """
    # Get public datasets and user's own datasets
    result = await db.execute(
        select(Dataset).where(
            (Dataset.is_public == True) | (Dataset.created_by == current_user.id)
        )
    )
    datasets = result.scalars().all()

    return [dataset.to_info_dict() for dataset in datasets]


@router.get("/datasets/{dataset_id}", response_model=DatasetInfo)
async def get_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get dataset details by ID
    """
    result = await db.execute(
        select(Dataset).where(
            and_(
                Dataset.id == dataset_id,
                (Dataset.is_public == True) | (Dataset.created_by == current_user.id),
            )
        )
    )
    dataset = result.scalar_one_or_none()

    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found",
        )

    return dataset.to_info_dict()


@router.post(
    "/datasets", response_model=DatasetInfo, status_code=status.HTTP_201_CREATED
)
async def create_dataset(
    dataset_create: DatasetCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new dataset
    """
    # Check for name conflict
    name_check = await db.execute(
        select(Dataset).where(
            and_(
                Dataset.name == dataset_create.name,
                Dataset.created_by == current_user.id,
            )
        )
    )
    if name_check.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dataset with this name already exists",
        )

    new_dataset = Dataset(
        name=dataset_create.name,
        description=dataset_create.description,
        is_public=dataset_create.is_public,
        created_by=current_user.id,
        is_active=True,
    )

    db.add(new_dataset)
    await db.commit()
    await db.refresh(new_dataset)

    return new_dataset.to_info_dict()


@router.post("/datasets/{dataset_id}/upload", response_model=DatasetUploadResponse)
async def upload_dataset_samples(
    dataset_id: int,
    files: list[UploadFile] = File(...),
    gesture_label: str = Query(..., description="Gesture label for uploaded samples"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload samples to a dataset
    """
    import os

    # Verify dataset exists and user has access
    result = await db.execute(
        select(Dataset).where(
            and_(
                Dataset.id == dataset_id,
                Dataset.created_by == current_user.id,
            )
        )
    )
    dataset = result.scalar_one_or_none()

    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found or access denied",
        )

    samples_added = 0
    samples_rejected = 0

    # Create upload directory
    upload_dir = os.path.join(settings.UPLOAD_DIR, f"dataset_{dataset_id}")
    os.makedirs(upload_dir, exist_ok=True)

    for file in files:
        # Validate file type
        if not file.content_type.startswith(("image/", "video/")):
            samples_rejected += 1
            continue

        try:
            # Save file
            file_content = await file.read()
            file_ext = os.path.splitext(file.filename)[1]
            file_name = f"{gesture_label}_{datetime.utcnow().timestamp()}{file_ext}"
            file_path = os.path.join(upload_dir, file_name)

            with open(file_path, "wb") as f:
                f.write(file_content)

            # Create sample record
            sample = DatasetSample(
                dataset_id=dataset_id,
                gesture_label=gesture_label,
                file_path=file_path,
                source="upload",
                is_valid=True,
            )
            db.add(sample)
            samples_added += 1

        except Exception:
            samples_rejected += 1

    # Update dataset statistics
    dataset.total_samples += samples_added
    dataset.updated_at = datetime.utcnow()

    await db.commit()

    return DatasetUploadResponse(
        success=True,
        dataset_id=dataset_id,
        samples_added=samples_added,
        samples_rejected=samples_rejected,
        message=f"Added {samples_added} samples to dataset",
    )


@router.delete("/datasets/{dataset_id}")
async def delete_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a dataset
    """
    result = await db.execute(
        select(Dataset).where(
            and_(
                Dataset.id == dataset_id,
                Dataset.created_by == current_user.id,
            )
        )
    )
    dataset = result.scalar_one_or_none()

    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found or access denied",
        )

    # Check if dataset is being used in any active training jobs
    active_jobs = await db.execute(
        select(TrainingJob).where(
            and_(
                TrainingJob.dataset_id == dataset_id,
                TrainingJob.status == "running",
            )
        )
    )
    if active_jobs.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete dataset being used in active training",
        )

    await db.delete(dataset)
    await db.commit()

    return {"success": True, "message": "Dataset deleted successfully"}


# Demo/Test Routes


@router.get("/status")
async def get_training_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get overall training system status
    """
    # Count running jobs
    running_result = await db.execute(
        select(func.count(TrainingJob.id)).where(TrainingJob.status == "running")
    )
    running_jobs = running_result.scalar() or 0

    # Count total jobs for user
    user_jobs_result = await db.execute(
        select(func.count(TrainingJob.id)).where(TrainingJob.user_id == current_user.id)
    )
    user_total_jobs = user_jobs_result.scalar() or 0

    # Count available datasets
    datasets_result = await db.execute(
        select(func.count(Dataset.id)).where(
            (Dataset.is_public == True) | (Dataset.created_by == current_user.id)
        )
    )
    available_datasets = datasets_result.scalar() or 0

    return {
        "system_status": "online",
        "running_jobs": running_jobs,
        "user_total_jobs": user_total_jobs,
        "available_datasets": available_datasets,
        "gpu_available": False,  # Would check actual GPU availability
        "max_concurrent_jobs": 2,
    }


@router.get("/demo/metrics")
async def get_demo_training_metrics():
    """
    Get demo training metrics for UI testing
    """
    return {
        "currentEpoch": 25,
        "totalEpochs": 50,
        "trainLoss": 0.342,
        "valLoss": 0.456,
        "trainAccuracy": 89.5,
        "valAccuracy": 87.2,
        "learningRate": 0.0008,
        "batchSize": 32,
        "estimatedTimeRemaining": "12 min",
    }
