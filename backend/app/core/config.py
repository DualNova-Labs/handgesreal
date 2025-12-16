"""
Application Configuration Settings
Manages all configuration for the Gesture Talk backend
"""

import os
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables
    """

    # Application Info
    APP_NAME: str = "Gesture Talk API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database Configuration
    DATABASE_URL: str = "sqlite+aiosqlite:///./gesture_talk.db"

    # JWT Authentication
    SECRET_KEY: str = "your-secret-key-change-in-production-gesture-talk-2024"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS Configuration
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
    ]

    # File Storage Paths
    BASE_DIR: str = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    STATIC_DIR: str = os.path.join(BASE_DIR, "static")
    UPLOAD_DIR: str = os.path.join(STATIC_DIR, "uploads")
    MODEL_DIR: str = os.path.join(BASE_DIR, "ml_models")
    AUDIO_DIR: str = os.path.join(STATIC_DIR, "audio")

    # ML Model Configuration
    DEFAULT_MODEL_NAME: str = "gesture_recognition_v1"
    MODEL_INPUT_SHAPE: tuple = (
        21,
        3,
    )  # MediaPipe hand landmarks: 21 points, 3 coords each
    NUM_GESTURE_CLASSES: int = 26  # A-Z letters for ASL alphabet
    CONFIDENCE_THRESHOLD: float = 0.7

    # Recognition Settings
    MAX_HANDS: int = 2
    MIN_DETECTION_CONFIDENCE: float = 0.7
    MIN_TRACKING_CONFIDENCE: float = 0.5

    # Training Configuration
    DEFAULT_BATCH_SIZE: int = 32
    DEFAULT_EPOCHS: int = 50
    DEFAULT_LEARNING_RATE: float = 0.001
    VALIDATION_SPLIT: float = 0.2

    # Text-to-Speech Configuration
    TTS_LANGUAGE: str = "en"
    TTS_SLOW: bool = False

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds

    # WebSocket Configuration
    WS_HEARTBEAT_INTERVAL: int = 30  # seconds
    WS_MAX_MESSAGE_SIZE: int = 1048576  # 1MB

    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Create settings instance
settings = Settings()


# Gesture categories mapping
GESTURE_CATEGORIES = {
    "greetings": ["hello", "goodbye", "good_morning", "good_night"],
    "polite": ["please", "thank_you", "sorry", "excuse_me"],
    "emotions": ["happy", "sad", "angry", "love", "surprised"],
    "questions": ["what", "where", "when", "why", "how", "who"],
    "numbers": ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
    "alphabet": list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    "common": ["yes", "no", "help", "stop", "more", "eat", "drink", "water"],
    "emergency": ["help", "emergency", "call", "police", "hospital"],
}

# ASL gesture to text mapping
ASL_GESTURES = {
    # Alphabet
    **{letter: letter for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"},
    # Common phrases
    "hello": "Hello",
    "goodbye": "Goodbye",
    "thank_you": "Thank you",
    "please": "Please",
    "sorry": "Sorry",
    "yes": "Yes",
    "no": "No",
    "help": "Help",
    "i_love_you": "I love you",
    "good_morning": "Good morning",
    "good_night": "Good night",
    "how_are_you": "How are you?",
    "my_name": "My name is",
    "nice_to_meet": "Nice to meet you",
    "water": "Water",
    "food": "Food",
    "hungry": "Hungry",
    "thirsty": "Thirsty",
    "happy": "Happy",
    "sad": "Sad",
    "angry": "Angry",
    "tired": "Tired",
    "sick": "Sick",
    "stop": "Stop",
    "go": "Go",
    "come": "Come",
    "wait": "Wait",
}
