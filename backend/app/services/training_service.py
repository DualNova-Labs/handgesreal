"""
Training Service
Handles model training operations, dataset management, and job monitoring
"""

import asyncio
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.dataset import Dataset, DatasetSample
from app.models.model import MLModel, TrainingJob, TrainingMetrics


class TrainingService:
    """
    Service for managing model training operations

    This service handles:
    - Training job creation and management
    - Dataset management
    - Training progress monitoring
    - Model evaluation
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.active_jobs: Dict[int, Dict] = {}

    async def create_training_job(
        self,
        user_id: int,
        config: Dict[str, Any],
    ) -> TrainingJob:
        """
        Create a new training job

        Args:
            user_id: User ID creating the job
            config: Training configuration

        Returns:
            TrainingJob: The created job
        """
        job = TrainingJob(
            user_id=user_id,
            status="pending",
            config=config,
            dataset_id=config.get("dataset_id"),
            total_epochs=config.get("epochs", 50),
            learning_rate=config.get("learning_rate", 0.001),
            batch_size=config.get("batch_size", 32),
        )

        self.db.add(job)
        await self.db.commit()
        await self.db.refresh(job)

        logger.info(f"Created training job {job.id} for user {user_id}")
        return job

    async def start_training(self, job_id: int) -> bool:
        """
        Start a training job

        Args:
            job_id: Job ID to start

        Returns:
            bool: True if started successfully
        """
        job = await self.get_job_by_id(job_id)

        if not job:
            return False

        if job.status not in ["pending", "paused"]:
            logger.warning(f"Cannot start job {job_id} with status {job.status}")
            return False

        job.status = "running"
        job.started_at = datetime.utcnow()
        await self.db.commit()

        # Store in active jobs
        self.active_jobs[job_id] = {
            "started_at": datetime.utcnow(),
            "current_epoch": 0,
        }

        # In production, this would trigger async training task
        # e.g., celery_app.send_task('train_model', args=[job_id])

        logger.info(f"Started training job {job_id}")
        return True

    async def stop_training(self, job_id: int, save_checkpoint: bool = True) -> bool:
        """
        Stop a running training job

        Args:
            job_id: Job ID to stop
            save_checkpoint: Whether to save current checkpoint

        Returns:
            bool: True if stopped successfully
        """
        job = await self.get_job_by_id(job_id)

        if not job:
            return False

        if job.status != "running":
            logger.warning(f"Cannot stop job {job_id} with status {job.status}")
            return False

        job.status = "cancelled"
        job.completed_at = datetime.utcnow()
        await self.db.commit()

        # Remove from active jobs
        if job_id in self.active_jobs:
            del self.active_jobs[job_id]

        logger.info(f"Stopped training job {job_id}")
        return True

    async def pause_training(self, job_id: int) -> bool:
        """
        Pause a running training job

        Args:
            job_id: Job ID to pause

        Returns:
            bool: True if paused successfully
        """
        job = await self.get_job_by_id(job_id)

        if not job or job.status != "running":
            return False

        job.status = "paused"
        await self.db.commit()

        logger.info(f"Paused training job {job_id}")
        return True

    async def resume_training(self, job_id: int) -> bool:
        """
        Resume a paused training job

        Args:
            job_id: Job ID to resume

        Returns:
            bool: True if resumed successfully
        """
        job = await self.get_job_by_id(job_id)

        if not job or job.status != "paused":
            return False

        job.status = "running"
        await self.db.commit()

        logger.info(f"Resumed training job {job_id}")
        return True

    async def update_job_progress(
        self,
        job_id: int,
        epoch: int,
        train_loss: float,
        val_loss: float,
        train_accuracy: float,
        val_accuracy: float,
    ) -> bool:
        """
        Update training job progress

        Args:
            job_id: Job ID
            epoch: Current epoch number
            train_loss: Training loss
            val_loss: Validation loss
            train_accuracy: Training accuracy
            val_accuracy: Validation accuracy

        Returns:
            bool: True if updated successfully
        """
        job = await self.get_job_by_id(job_id)

        if not job:
            return False

        # Update job progress
        job.update_progress(epoch, train_loss, val_loss, train_accuracy, val_accuracy)

        # Save metrics history
        metrics = TrainingMetrics(
            job_id=job_id,
            epoch=epoch,
            train_loss=train_loss,
            val_loss=val_loss,
            train_accuracy=train_accuracy,
            val_accuracy=val_accuracy,
            learning_rate=job.learning_rate,
        )
        self.db.add(metrics)

        await self.db.commit()
        return True

    async def complete_training(
        self,
        job_id: int,
        model_path: Optional[str] = None,
        final_accuracy: Optional[float] = None,
    ) -> bool:
        """
        Mark a training job as completed

        Args:
            job_id: Job ID
            model_path: Path to trained model file
            final_accuracy: Final model accuracy

        Returns:
            bool: True if completed successfully
        """
        job = await self.get_job_by_id(job_id)

        if not job:
            return False

        job.complete()

        # Create model record if training was successful
        if model_path and final_accuracy:
            config = job.config or {}
            model = MLModel(
                name=config.get("model_name", f"Model_{job_id}"),
                model_type=config.get("model_type", "CNN"),
                version="1.0.0",
                file_path=model_path,
                accuracy=final_accuracy,
                training_samples=config.get("training_samples", 0),
                training_time=(job.completed_at - job.started_at).total_seconds()
                if job.started_at
                else 0,
                epochs_trained=job.current_epoch,
                is_active=True,
            )
            self.db.add(model)
            job.model_id = model.id

        await self.db.commit()

        # Remove from active jobs
        if job_id in self.active_jobs:
            del self.active_jobs[job_id]

        logger.info(f"Completed training job {job_id}")
        return True

    async def fail_training(self, job_id: int, error_message: str) -> bool:
        """
        Mark a training job as failed

        Args:
            job_id: Job ID
            error_message: Error description

        Returns:
            bool: True if updated successfully
        """
        job = await self.get_job_by_id(job_id)

        if not job:
            return False

        job.fail(error_message)
        await self.db.commit()

        # Remove from active jobs
        if job_id in self.active_jobs:
            del self.active_jobs[job_id]

        logger.error(f"Training job {job_id} failed: {error_message}")
        return True

    async def get_job_by_id(self, job_id: int) -> Optional[TrainingJob]:
        """
        Get a training job by ID

        Args:
            job_id: Job ID

        Returns:
            TrainingJob: The job or None
        """
        result = await self.db.execute(
            select(TrainingJob).where(TrainingJob.id == job_id)
        )
        return result.scalar_one_or_none()

    async def get_user_jobs(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Get training jobs for a user

        Args:
            user_id: User ID
            page: Page number
            page_size: Items per page
            status: Filter by status

        Returns:
            dict: Paginated job list
        """
        query = select(TrainingJob).where(TrainingJob.user_id == user_id)

        if status:
            query = query.where(TrainingJob.status == status)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        # Apply pagination
        offset = (page - 1) * page_size
        query = (
            query.offset(offset)
            .limit(page_size)
            .order_by(TrainingJob.created_at.desc())
        )

        result = await self.db.execute(query)
        jobs = result.scalars().all()

        return {
            "jobs": [job.to_dict() for job in jobs],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }

    async def get_job_metrics(self, job_id: int) -> List[TrainingMetrics]:
        """
        Get metrics history for a job

        Args:
            job_id: Job ID

        Returns:
            list: List of training metrics
        """
        result = await self.db.execute(
            select(TrainingMetrics)
            .where(TrainingMetrics.job_id == job_id)
            .order_by(TrainingMetrics.epoch)
        )
        return list(result.scalars().all())

    # Dataset Management

    async def create_dataset(
        self,
        name: str,
        user_id: int,
        description: Optional[str] = None,
        is_public: bool = False,
    ) -> Dataset:
        """
        Create a new dataset

        Args:
            name: Dataset name
            user_id: User ID creating the dataset
            description: Dataset description
            is_public: Whether dataset is public

        Returns:
            Dataset: The created dataset
        """
        dataset = Dataset(
            name=name,
            description=description,
            is_public=is_public,
            created_by=user_id,
            is_active=True,
        )

        self.db.add(dataset)
        await self.db.commit()
        await self.db.refresh(dataset)

        logger.info(f"Created dataset {dataset.id}: {name}")
        return dataset

    async def get_dataset_by_id(self, dataset_id: int) -> Optional[Dataset]:
        """
        Get a dataset by ID

        Args:
            dataset_id: Dataset ID

        Returns:
            Dataset: The dataset or None
        """
        result = await self.db.execute(
            select(Dataset)
            .options(selectinload(Dataset.samples))
            .where(Dataset.id == dataset_id)
        )
        return result.scalar_one_or_none()

    async def get_available_datasets(self, user_id: int) -> List[Dataset]:
        """
        Get datasets available to a user

        Args:
            user_id: User ID

        Returns:
            list: Available datasets
        """
        result = await self.db.execute(
            select(Dataset).where(
                (Dataset.is_public == True) | (Dataset.created_by == user_id)
            )
        )
        return list(result.scalars().all())

    async def add_sample_to_dataset(
        self,
        dataset_id: int,
        gesture_label: str,
        file_path: Optional[str] = None,
        landmark_data: Optional[Dict] = None,
        source: str = "upload",
    ) -> Optional[DatasetSample]:
        """
        Add a sample to a dataset

        Args:
            dataset_id: Dataset ID
            gesture_label: Label for the gesture
            file_path: Path to sample file
            landmark_data: Hand landmark data
            source: Sample source

        Returns:
            DatasetSample: The created sample or None
        """
        try:
            sample = DatasetSample(
                dataset_id=dataset_id,
                gesture_label=gesture_label,
                file_path=file_path,
                landmark_data=landmark_data,
                source=source,
                is_valid=True,
            )

            self.db.add(sample)

            # Update dataset statistics
            dataset = await self.get_dataset_by_id(dataset_id)
            if dataset:
                dataset.total_samples += 1
                dataset.updated_at = datetime.utcnow()

            await self.db.commit()
            await self.db.refresh(sample)

            return sample

        except Exception as e:
            logger.error(f"Error adding sample to dataset: {e}")
            return None

    async def delete_dataset(self, dataset_id: int) -> bool:
        """
        Delete a dataset

        Args:
            dataset_id: Dataset ID

        Returns:
            bool: True if deleted successfully
        """
        dataset = await self.get_dataset_by_id(dataset_id)

        if not dataset:
            return False

        await self.db.delete(dataset)
        await self.db.commit()

        logger.info(f"Deleted dataset {dataset_id}")
        return True

    def get_active_jobs_count(self) -> int:
        """Get count of active training jobs"""
        return len(self.active_jobs)

    async def get_training_stats(self, user_id: int) -> Dict[str, Any]:
        """
        Get training statistics for a user

        Args:
            user_id: User ID

        Returns:
            dict: Training statistics
        """
        # Total jobs
        total_jobs_result = await self.db.execute(
            select(func.count(TrainingJob.id)).where(TrainingJob.user_id == user_id)
        )
        total_jobs = total_jobs_result.scalar() or 0

        # Completed jobs
        completed_jobs_result = await self.db.execute(
            select(func.count(TrainingJob.id)).where(
                TrainingJob.user_id == user_id, TrainingJob.status == "completed"
            )
        )
        completed_jobs = completed_jobs_result.scalar() or 0

        # Best accuracy achieved
        best_accuracy_result = await self.db.execute(
            select(func.max(TrainingJob.best_accuracy)).where(
                TrainingJob.user_id == user_id
            )
        )
        best_accuracy = best_accuracy_result.scalar() or 0.0

        # Total datasets
        datasets_result = await self.db.execute(
            select(func.count(Dataset.id)).where(
                (Dataset.is_public == True) | (Dataset.created_by == user_id)
            )
        )
        total_datasets = datasets_result.scalar() or 0

        return {
            "total_jobs": total_jobs,
            "completed_jobs": completed_jobs,
            "best_accuracy": best_accuracy,
            "total_datasets": total_datasets,
            "active_jobs": self.get_active_jobs_count(),
        }
