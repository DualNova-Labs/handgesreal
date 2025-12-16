"""
Pytest configuration and fixtures for Gesture Talk Backend tests
"""

import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import create_access_token, get_password_hash
from app.models.user import User
from httpx import AsyncClient
from main import app
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

# Test database URL - use SQLite for testing
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_gesture_talk.db"


# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool,
)

# Create test session factory
test_async_session_maker = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Create a fresh database session for each test.
    Tables are created before the test and dropped after.
    """
    # Create all tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with test_async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

    # Drop all tables after test
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    Create an async HTTP client for testing API endpoints.
    Overrides the database dependency to use the test database.
    """

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def test_user(db_session: AsyncSession) -> User:
    """
    Create a test user in the database.
    """
    user = User(
        email="test@example.com",
        hashed_password=get_password_hash("testpassword123"),
        name="Test User",
        role="User",
        is_active=True,
        is_verified=True,
        preferences={
            "theme": "light",
            "notifications": True,
            "language": "en",
            "voice_speed": 1.0,
            "voice_type": "default",
        },
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def test_admin_user(db_session: AsyncSession) -> User:
    """
    Create an admin test user in the database.
    """
    user = User(
        email="admin@example.com",
        hashed_password=get_password_hash("adminpassword123"),
        name="Admin User",
        role="Administrator",
        is_active=True,
        is_verified=True,
        preferences={
            "theme": "dark",
            "notifications": True,
            "language": "en",
            "voice_speed": 1.0,
            "voice_type": "default",
        },
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def auth_token(test_user: User) -> str:
    """
    Generate an authentication token for the test user.
    """
    token_data = {
        "sub": str(test_user.id),
        "email": test_user.email,
        "role": test_user.role,
    }
    return create_access_token(token_data)


@pytest.fixture
def admin_auth_token(test_admin_user: User) -> str:
    """
    Generate an authentication token for the admin test user.
    """
    token_data = {
        "sub": str(test_admin_user.id),
        "email": test_admin_user.email,
        "role": test_admin_user.role,
    }
    return create_access_token(token_data)


@pytest.fixture
def auth_headers(auth_token: str) -> dict:
    """
    Create authorization headers with the test user token.
    """
    return {"Authorization": f"Bearer {auth_token}"}


@pytest.fixture
def admin_auth_headers(admin_auth_token: str) -> dict:
    """
    Create authorization headers with the admin user token.
    """
    return {"Authorization": f"Bearer {admin_auth_token}"}


@pytest.fixture
def sample_gesture_data() -> dict:
    """
    Sample gesture data for testing.
    """
    return {
        "name": "Test Gesture",
        "description": "A test gesture for unit testing",
        "category_id": 1,
        "difficulty": "Easy",
        "usage_frequency": "High",
        "model_accuracy": 95.0,
        "instructions": "Hold up your hand and wave",
        "tips": "Keep your fingers spread apart",
    }


@pytest.fixture
def sample_recognition_request() -> dict:
    """
    Sample recognition request data for testing.
    """
    return {
        "image_data": "base64_encoded_test_image_data",
        "timestamp": "2024-01-01T12:00:00Z",
        "session_id": "test-session-123",
    }


@pytest.fixture
def sample_training_config() -> dict:
    """
    Sample training configuration for testing.
    """
    return {
        "model_name": "test_model",
        "model_type": "CNN",
        "dataset_id": 1,
        "epochs": 10,
        "batch_size": 16,
        "learning_rate": 0.001,
        "validation_split": 0.2,
    }


# Utility functions for tests


def assert_status_code(response, expected_code: int):
    """Helper to assert response status code with better error messages."""
    assert response.status_code == expected_code, (
        f"Expected status code {expected_code}, "
        f"got {response.status_code}. "
        f"Response: {response.text}"
    )


def assert_json_response(response):
    """Helper to assert response is valid JSON."""
    try:
        return response.json()
    except Exception as e:
        pytest.fail(f"Response is not valid JSON: {response.text}. Error: {e}")
