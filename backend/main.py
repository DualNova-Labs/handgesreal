"""
Gesture Talk Backend - Main Application Entry Point
AI-powered real-time sign language recognition and translation system
"""

import os
from contextlib import asynccontextmanager

from app.api.routes import (
    auth,
    gestures,
    models,
    recognition,
    stats,
    training,
    translations,
    users,
)
from app.core.config import settings
from app.core.database import create_tables, get_db
from app.services.model_service import ModelService
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler for startup and shutdown events
    """
    # Startup
    logger.info("Starting Gesture Talk Backend...")

    # Create database tables
    await create_tables()
    logger.info("Database tables initialized")

    # Initialize ML model service
    model_service = ModelService()
    await model_service.load_default_model()
    app.state.model_service = model_service
    logger.info("ML Model service initialized")

    # Create necessary directories
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.MODEL_DIR, exist_ok=True)
    os.makedirs(settings.AUDIO_DIR, exist_ok=True)
    logger.info("Required directories created")

    logger.info("Gesture Talk Backend started successfully!")

    yield

    # Shutdown
    logger.info("Shutting down Gesture Talk Backend...")
    # Cleanup resources if needed
    logger.info("Gesture Talk Backend shut down complete")


# Create FastAPI application instance
app = FastAPI(
    title=settings.APP_NAME,
    description="""
    ## Gesture Talk API

    AI-powered real-time sign language recognition and translation system.

    ### Features:
    - **Real-time Gesture Recognition**: Detect and classify sign language gestures
    - **Text-to-Speech**: Convert recognized gestures to speech
    - **Gesture Library**: Browse and learn supported gestures
    - **Translation History**: Track all translations
    - **AI Training**: Train and improve recognition models
    - **User Management**: Authentication and user profiles

    ### Endpoints:
    - `/api/auth` - Authentication (login, signup, token refresh)
    - `/api/users` - User management
    - `/api/gestures` - Gesture library CRUD operations
    - `/api/recognition` - Real-time gesture recognition (REST + WebSocket)
    - `/api/translations` - Translation history
    - `/api/models` - ML model management
    - `/api/training` - Model training operations
    - `/api/stats` - Dashboard statistics
    """,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files directory for serving uploads
app.mount("/static", StaticFiles(directory=settings.STATIC_DIR), name="static")

# Include API routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(gestures.router, prefix="/api/gestures", tags=["Gestures"])
app.include_router(recognition.router, prefix="/api/recognition", tags=["Recognition"])
app.include_router(
    translations.router, prefix="/api/translations", tags=["Translations"]
)
app.include_router(models.router, prefix="/api/models", tags=["Models"])
app.include_router(training.router, prefix="/api/training", tags=["Training"])
app.include_router(stats.router, prefix="/api/stats", tags=["Statistics"])


@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint - API health check and information
    """
    return {
        "message": "Welcome to Gesture Talk API",
        "version": settings.APP_VERSION,
        "status": "online",
        "docs": "/api/docs",
        "endpoints": {
            "auth": "/api/auth",
            "users": "/api/users",
            "gestures": "/api/gestures",
            "recognition": "/api/recognition",
            "translations": "/api/translations",
            "models": "/api/models",
            "training": "/api/training",
            "stats": "/api/stats",
        },
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint for monitoring
    """
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info",
    )
