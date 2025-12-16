"""
Database Configuration and Connection Management
Handles SQLAlchemy async database setup for Gesture Talk
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
    pool_pre_ping=True,
)

# Create async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Naming convention for constraints
convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=convention)


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy models
    """

    metadata = metadata


async def create_tables() -> None:
    """
    Create all database tables
    Called on application startup
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables() -> None:
    """
    Drop all database tables
    Use with caution - primarily for testing
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency to get database session
    Used in FastAPI routes for dependency injection

    Yields:
        AsyncSession: Database session

    Example:
        @router.get("/items")
        async def get_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """
    Context manager for database session
    Used in services and background tasks

    Example:
        async with get_db_context() as db:
            result = await db.execute(query)
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """
    Initialize database with default data
    Called after table creation for seeding
    """
    from app.core.security import get_password_hash
    from app.models.gesture import Gesture, GestureCategory
    from app.models.user import User

    async with get_db_context() as db:
        # Check if data already exists
        from sqlalchemy import select

        result = await db.execute(select(User).limit(1))
        if result.scalar_one_or_none() is not None:
            return  # Database already initialized

        # Create default admin user
        admin_user = User(
            email="admin@gesturetalk.com",
            hashed_password=get_password_hash("admin123"),
            name="Admin User",
            role="Administrator",
            is_active=True,
            is_verified=True,
        )
        db.add(admin_user)

        # Create demo user
        demo_user = User(
            email="demo@gesturetalk.com",
            hashed_password=get_password_hash("demo123"),
            name="Demo User",
            role="Researcher",
            is_active=True,
            is_verified=True,
        )
        db.add(demo_user)

        # Create default gesture categories
        categories = [
            GestureCategory(
                name="Greetings",
                description="Common greeting gestures",
                icon="👋",
            ),
            GestureCategory(
                name="Polite",
                description="Polite expressions and phrases",
                icon="🙏",
            ),
            GestureCategory(
                name="Emotions",
                description="Emotional expressions",
                icon="😊",
            ),
            GestureCategory(
                name="Questions",
                description="Question words and phrases",
                icon="❓",
            ),
            GestureCategory(
                name="Numbers",
                description="Numeric gestures 0-9",
                icon="🔢",
            ),
            GestureCategory(
                name="Alphabet",
                description="ASL alphabet letters A-Z",
                icon="🔤",
            ),
            GestureCategory(
                name="Common",
                description="Common everyday gestures",
                icon="💬",
            ),
            GestureCategory(
                name="Emergency",
                description="Emergency and urgent gestures",
                icon="🚨",
            ),
        ]

        for category in categories:
            db.add(category)

        # Create some default gestures
        default_gestures = [
            Gesture(
                name="Hello",
                description="Basic greeting gesture - wave hand",
                category_id=1,
                difficulty="Easy",
                usage_frequency="High",
                model_accuracy=97.0,
            ),
            Gesture(
                name="Thank You",
                description="Expression of gratitude",
                category_id=2,
                difficulty="Easy",
                usage_frequency="High",
                model_accuracy=95.0,
            ),
            Gesture(
                name="Please",
                description="Polite request gesture",
                category_id=2,
                difficulty="Easy",
                usage_frequency="High",
                model_accuracy=94.0,
            ),
            Gesture(
                name="I Love You",
                description="ILY handshape - thumb, index, and pinky extended",
                category_id=3,
                difficulty="Medium",
                usage_frequency="Medium",
                model_accuracy=91.0,
            ),
            Gesture(
                name="Help",
                description="Request for assistance",
                category_id=8,
                difficulty="Easy",
                usage_frequency="Medium",
                model_accuracy=89.0,
            ),
            Gesture(
                name="Good Morning",
                description="Morning greeting gesture",
                category_id=1,
                difficulty="Medium",
                usage_frequency="Medium",
                model_accuracy=92.0,
            ),
        ]

        for gesture in default_gestures:
            db.add(gesture)

        await db.commit()


async def check_db_connection() -> bool:
    """
    Check if database connection is healthy

    Returns:
        bool: True if connection is successful
    """
    try:
        async with engine.connect() as conn:
            await conn.execute("SELECT 1")
        return True
    except Exception:
        return False
