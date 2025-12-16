"""Initial migration - create all tables

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all initial database tables."""

    # Users table
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False, default="User"),
        sa.Column("avatar", sa.String(length=500), nullable=True),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column("is_verified", sa.Boolean(), nullable=False, default=False),
        sa.Column("preferences", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("last_login", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    # Gesture categories table
    op.create_table(
        "gesture_categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("icon", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gesture_categories")),
        sa.UniqueConstraint("name", name=op.f("uq_gesture_categories_name")),
    )

    # Gestures table
    op.create_table(
        "gestures",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False, default="Medium"),
        sa.Column(
            "usage_frequency", sa.String(length=20), nullable=False, default="Medium"
        ),
        sa.Column("video_url", sa.String(length=500), nullable=True),
        sa.Column("image_url", sa.String(length=500), nullable=True),
        sa.Column("thumbnail_url", sa.String(length=500), nullable=True),
        sa.Column("landmark_data_path", sa.String(length=500), nullable=True),
        sa.Column("model_accuracy", sa.Float(), nullable=False, default=0.0),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.Column("tips", sa.Text(), nullable=True),
        sa.Column("recognition_count", sa.Integer(), nullable=False, default=0),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["gesture_categories.id"],
            name=op.f("fk_gestures_category_id_gesture_categories"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gestures")),
        sa.UniqueConstraint("name", name=op.f("uq_gestures_name")),
    )
    op.create_index(op.f("ix_gestures_name"), "gestures", ["name"], unique=True)

    # Datasets table
    op.create_table(
        "datasets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("total_samples", sa.Integer(), nullable=False, default=0),
        sa.Column("num_gestures", sa.Integer(), nullable=False, default=0),
        sa.Column("quality_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("file_path", sa.String(length=500), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=False, default=0),
        sa.Column("is_public", sa.Boolean(), nullable=False, default=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column("is_processed", sa.Boolean(), nullable=False, default=False),
        sa.Column("gesture_distribution", sa.JSON(), nullable=True),
        sa.Column("preprocessing_config", sa.JSON(), nullable=True),
        sa.Column("statistics", sa.JSON(), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("last_used_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name=op.f("fk_datasets_created_by_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_datasets")),
    )
    op.create_index(op.f("ix_datasets_name"), "datasets", ["name"], unique=False)

    # Dataset samples table
    op.create_table(
        "dataset_samples",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.Integer(), nullable=False),
        sa.Column("gesture_label", sa.String(length=100), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=True),
        sa.Column("landmark_data", sa.JSON(), nullable=True),
        sa.Column("normalized_landmarks", sa.JSON(), nullable=True),
        sa.Column("sample_metadata", sa.JSON(), nullable=True),
        sa.Column("source", sa.String(length=100), nullable=True),
        sa.Column("is_valid", sa.Boolean(), nullable=False, default=True),
        sa.Column("quality_score", sa.Float(), nullable=False, default=100.0),
        sa.Column("validation_errors", sa.JSON(), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("frame_count", sa.Integer(), nullable=False, default=1),
        sa.Column("hand_detected", sa.Boolean(), nullable=False, default=True),
        sa.Column("hand_confidence", sa.Float(), nullable=False, default=0.0),
        sa.Column("handedness", sa.String(length=10), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_dataset_samples_dataset_id_datasets"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dataset_samples")),
    )
    op.create_index(
        op.f("ix_dataset_samples_dataset_id"),
        "dataset_samples",
        ["dataset_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_dataset_samples_gesture_label"),
        "dataset_samples",
        ["gesture_label"],
        unique=False,
    )

    # ML Models table
    op.create_table(
        "ml_models",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("model_type", sa.String(length=50), nullable=False, default="CNN"),
        sa.Column("version", sa.String(length=50), nullable=False, default="1.0.0"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("file_path", sa.String(length=500), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=False, default=0),
        sa.Column("accuracy", sa.Float(), nullable=False, default=0.0),
        sa.Column("precision_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("recall_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("f1_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("num_classes", sa.Integer(), nullable=False, default=26),
        sa.Column("input_shape", sa.JSON(), nullable=True),
        sa.Column("architecture", sa.JSON(), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, default=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column("training_samples", sa.Integer(), nullable=False, default=0),
        sa.Column("training_time", sa.Float(), nullable=False, default=0.0),
        sa.Column("epochs_trained", sa.Integer(), nullable=False, default=0),
        sa.Column("supported_gestures", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ml_models")),
    )
    op.create_index(op.f("ix_ml_models_name"), "ml_models", ["name"], unique=False)

    # Training jobs table
    op.create_table(
        "training_jobs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("model_id", sa.Integer(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, default="pending"),
        sa.Column("config", sa.JSON(), nullable=True),
        sa.Column("dataset_id", sa.Integer(), nullable=True),
        sa.Column("current_epoch", sa.Integer(), nullable=False, default=0),
        sa.Column("total_epochs", sa.Integer(), nullable=False, default=50),
        sa.Column("progress_percentage", sa.Float(), nullable=False, default=0.0),
        sa.Column("train_loss", sa.Float(), nullable=False, default=0.0),
        sa.Column("val_loss", sa.Float(), nullable=False, default=0.0),
        sa.Column("train_accuracy", sa.Float(), nullable=False, default=0.0),
        sa.Column("val_accuracy", sa.Float(), nullable=False, default=0.0),
        sa.Column("learning_rate", sa.Float(), nullable=False, default=0.001),
        sa.Column("batch_size", sa.Integer(), nullable=False, default=32),
        sa.Column("best_accuracy", sa.Float(), nullable=False, default=0.0),
        sa.Column("best_epoch", sa.Integer(), nullable=False, default=0),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("estimated_time_remaining", sa.Float(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_training_jobs_dataset_id_datasets"),
        ),
        sa.ForeignKeyConstraint(
            ["model_id"],
            ["ml_models.id"],
            name=op.f("fk_training_jobs_model_id_ml_models"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_training_jobs_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_training_jobs")),
    )
    op.create_index(
        op.f("ix_training_jobs_status"), "training_jobs", ["status"], unique=False
    )
    op.create_index(
        op.f("ix_training_jobs_user_id"), "training_jobs", ["user_id"], unique=False
    )

    # Training metrics table
    op.create_table(
        "training_metrics",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("epoch", sa.Integer(), nullable=False),
        sa.Column("train_loss", sa.Float(), nullable=False),
        sa.Column("val_loss", sa.Float(), nullable=False),
        sa.Column("train_accuracy", sa.Float(), nullable=False),
        sa.Column("val_accuracy", sa.Float(), nullable=False),
        sa.Column("learning_rate", sa.Float(), nullable=False),
        sa.Column("batch_time", sa.Float(), nullable=True),
        sa.Column("timestamp", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["training_jobs.id"],
            name=op.f("fk_training_metrics_job_id_training_jobs"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_training_metrics")),
    )
    op.create_index(
        op.f("ix_training_metrics_job_id"), "training_metrics", ["job_id"], unique=False
    )

    # Translation sessions table
    op.create_table(
        "translation_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("session_name", sa.String(length=200), nullable=True),
        sa.Column("start_time", sa.DateTime(), nullable=False),
        sa.Column("end_time", sa.DateTime(), nullable=True),
        sa.Column("total_gestures", sa.Integer(), nullable=False, default=0),
        sa.Column("total_duration", sa.Float(), nullable=False, default=0.0),
        sa.Column("average_confidence", sa.Float(), nullable=False, default=0.0),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_translation_sessions_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_translation_sessions")),
    )
    op.create_index(
        op.f("ix_translation_sessions_user_id"),
        "translation_sessions",
        ["user_id"],
        unique=False,
    )

    # Translations table
    op.create_table(
        "translations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=True),
        sa.Column("gesture_id", sa.Integer(), nullable=True),
        sa.Column("original_gesture", sa.String(length=200), nullable=False),
        sa.Column("translated_text", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, default=0.0),
        sa.Column("duration", sa.Float(), nullable=False, default=0.0),
        sa.Column("audio_generated", sa.Boolean(), nullable=False, default=False),
        sa.Column("audio_url", sa.String(length=500), nullable=True),
        sa.Column("frame_count", sa.Integer(), nullable=False, default=1),
        sa.Column("hand_landmarks", sa.Text(), nullable=True),
        sa.Column("timestamp", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["gesture_id"],
            ["gestures.id"],
            name=op.f("fk_translations_gesture_id_gestures"),
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["translation_sessions.id"],
            name=op.f("fk_translations_session_id_translation_sessions"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_translations_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_translations")),
    )
    op.create_index(
        op.f("ix_translations_session_id"), "translations", ["session_id"], unique=False
    )
    op.create_index(
        op.f("ix_translations_timestamp"), "translations", ["timestamp"], unique=False
    )
    op.create_index(
        op.f("ix_translations_user_id"), "translations", ["user_id"], unique=False
    )


def downgrade() -> None:
    """Drop all tables."""
    op.drop_index(op.f("ix_translations_user_id"), table_name="translations")
    op.drop_index(op.f("ix_translations_timestamp"), table_name="translations")
    op.drop_index(op.f("ix_translations_session_id"), table_name="translations")
    op.drop_table("translations")

    op.drop_index(
        op.f("ix_translation_sessions_user_id"), table_name="translation_sessions"
    )
    op.drop_table("translation_sessions")

    op.drop_index(op.f("ix_training_metrics_job_id"), table_name="training_metrics")
    op.drop_table("training_metrics")

    op.drop_index(op.f("ix_training_jobs_user_id"), table_name="training_jobs")
    op.drop_index(op.f("ix_training_jobs_status"), table_name="training_jobs")
    op.drop_table("training_jobs")

    op.drop_index(op.f("ix_ml_models_name"), table_name="ml_models")
    op.drop_table("ml_models")

    op.drop_index(
        op.f("ix_dataset_samples_gesture_label"), table_name="dataset_samples"
    )
    op.drop_index(op.f("ix_dataset_samples_dataset_id"), table_name="dataset_samples")
    op.drop_table("dataset_samples")

    op.drop_index(op.f("ix_datasets_name"), table_name="datasets")
    op.drop_table("datasets")

    op.drop_index(op.f("ix_gestures_name"), table_name="gestures")
    op.drop_table("gestures")

    op.drop_table("gesture_categories")

    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
