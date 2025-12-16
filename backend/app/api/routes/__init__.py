"""
API Routes Package
Contains all route handlers for the Gesture Talk API
"""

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

__all__ = [
    "auth",
    "users",
    "gestures",
    "recognition",
    "translations",
    "models",
    "training",
    "stats",
]
