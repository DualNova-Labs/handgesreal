"""
Model Service
Handles ML model loading, inference, and gesture recognition
"""

import asyncio
import base64
import io
import os
from typing import Any, Optional

import numpy as np
from loguru import logger

from app.core.config import ASL_GESTURES, settings


class ModelService:
    """
    Service for managing ML models and performing gesture recognition inference

    This service handles:
    - Loading and managing TensorFlow/Keras models
    - Hand detection using MediaPipe
    - Gesture classification
    - Model switching and deployment
    """

    def __init__(self):
        self.model = None
        self.model_name = None
        self.model_loaded = False
        self.hands_detector = None
        self.gesture_labels = list(ASL_GESTURES.keys())
        self._lock = asyncio.Lock()

    async def load_default_model(self) -> bool:
        """
        Load the default gesture recognition model

        Returns:
            bool: True if model loaded successfully
        """
        try:
            logger.info("Loading default gesture recognition model...")

            # Initialize MediaPipe hands detector
            await self._initialize_mediapipe()

            # Try to load TensorFlow model if available
            model_path = os.path.join(
                settings.MODEL_DIR, f"{settings.DEFAULT_MODEL_NAME}.h5"
            )

            if os.path.exists(model_path):
                await self._load_tensorflow_model(model_path)
            else:
                logger.warning(
                    f"Model file not found at {model_path}. "
                    "Using demo mode with simulated recognition."
                )
                self.model = None

            self.model_name = settings.DEFAULT_MODEL_NAME
            self.model_loaded = True
            logger.info("Model service initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load default model: {e}")
            self.model_loaded = False
            return False

    async def _initialize_mediapipe(self) -> None:
        """
        Initialize MediaPipe hands detector
        """
        try:
            import mediapipe as mp

            self.mp_hands = mp.solutions.hands
            self.mp_drawing = mp.solutions.drawing_utils

            self.hands_detector = self.mp_hands.Hands(
                static_image_mode=True,
                max_num_hands=settings.MAX_HANDS,
                min_detection_confidence=settings.MIN_DETECTION_CONFIDENCE,
                min_tracking_confidence=settings.MIN_TRACKING_CONFIDENCE,
            )

            logger.info("MediaPipe hands detector initialized")

        except ImportError:
            logger.warning("MediaPipe not available. Hand detection will be simulated.")
            self.hands_detector = None

    async def _load_tensorflow_model(self, model_path: str) -> None:
        """
        Load a TensorFlow/Keras model from file

        Args:
            model_path: Path to the model file (.h5 or SavedModel)
        """
        try:
            import tensorflow as tf

            # Load model in a thread to avoid blocking
            loop = asyncio.get_event_loop()
            self.model = await loop.run_in_executor(
                None, tf.keras.models.load_model, model_path
            )

            logger.info(f"TensorFlow model loaded from {model_path}")

        except ImportError:
            logger.warning("TensorFlow not available. Using demo mode.")
            self.model = None
        except Exception as e:
            logger.error(f"Failed to load TensorFlow model: {e}")
            self.model = None

    async def detect_hands(self, image_data: bytes) -> dict:
        """
        Detect hands in an image and extract landmarks

        Args:
            image_data: Raw image bytes (JPEG/PNG)

        Returns:
            dict: Detection results including landmarks and hand data
        """
        try:
            import cv2

            # Convert bytes to numpy array
            nparr = np.frombuffer(image_data, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if image is None:
                return {
                    "hand_detected": False,
                    "error": "Failed to decode image",
                }

            # Convert BGR to RGB for MediaPipe
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

            if self.hands_detector is not None:
                # Process with MediaPipe
                results = self.hands_detector.process(image_rgb)

                if results.multi_hand_landmarks:
                    hands_data = []
                    all_landmarks = []

                    for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                        # Extract landmarks
                        landmarks = []
                        for lm in hand_landmarks.landmark:
                            landmarks.append(
                                {
                                    "x": lm.x,
                                    "y": lm.y,
                                    "z": lm.z,
                                    "visibility": getattr(lm, "visibility", 1.0),
                                }
                            )

                        all_landmarks.append(landmarks)

                        # Determine handedness
                        handedness = "Right"
                        if results.multi_handedness:
                            handedness = (
                                results.multi_handedness[idx].classification[0].label
                            )
                            confidence = (
                                results.multi_handedness[idx].classification[0].score
                            )
                        else:
                            confidence = 0.9

                        hands_data.append(
                            {
                                "landmarks": landmarks,
                                "handedness": handedness,
                                "confidence": confidence,
                            }
                        )

                    return {
                        "hand_detected": True,
                        "num_hands": len(hands_data),
                        "hands_data": hands_data,
                        "landmarks": all_landmarks[0] if all_landmarks else None,
                        "image_shape": image.shape,
                    }
                else:
                    return {
                        "hand_detected": False,
                        "error": "No hands detected in image",
                    }
            else:
                # Simulate detection for demo mode
                return await self._simulate_hand_detection()

        except ImportError:
            logger.warning("OpenCV not available. Using simulated detection.")
            return await self._simulate_hand_detection()
        except Exception as e:
            logger.error(f"Hand detection error: {e}")
            return {
                "hand_detected": False,
                "error": str(e),
            }

    async def _simulate_hand_detection(self) -> dict:
        """
        Simulate hand detection for demo/testing purposes

        Returns:
            dict: Simulated detection results
        """
        import random

        # Simulate detection with 80% success rate
        if random.random() > 0.2:
            # Generate fake landmarks (21 points)
            landmarks = []
            for i in range(21):
                landmarks.append(
                    {
                        "x": random.uniform(0.3, 0.7),
                        "y": random.uniform(0.3, 0.7),
                        "z": random.uniform(-0.1, 0.1),
                        "visibility": 1.0,
                    }
                )

            return {
                "hand_detected": True,
                "num_hands": 1,
                "hands_data": [
                    {
                        "landmarks": landmarks,
                        "handedness": "Right",
                        "confidence": random.uniform(0.85, 0.99),
                    }
                ],
                "landmarks": landmarks,
                "simulated": True,
            }
        else:
            return {
                "hand_detected": False,
                "error": "No hand detected (simulated)",
                "simulated": True,
            }

    async def classify_gesture(self, landmarks: list) -> dict:
        """
        Classify a gesture based on hand landmarks

        Args:
            landmarks: List of 21 hand landmark points

        Returns:
            dict: Classification results with gesture name and confidence
        """
        try:
            if self.model is not None:
                # Prepare input for model
                input_data = self._prepare_model_input(landmarks)

                # Run inference
                loop = asyncio.get_event_loop()
                predictions = await loop.run_in_executor(
                    None, self.model.predict, input_data
                )

                # Get top prediction
                predicted_idx = np.argmax(predictions[0])
                confidence = float(predictions[0][predicted_idx])

                if predicted_idx < len(self.gesture_labels):
                    gesture_name = self.gesture_labels[predicted_idx]
                else:
                    gesture_name = "Unknown"

                # Get translated text
                translated_text = ASL_GESTURES.get(gesture_name, gesture_name)

                return {
                    "recognized": confidence >= settings.CONFIDENCE_THRESHOLD,
                    "gesture": gesture_name,
                    "confidence": confidence,
                    "translated_text": translated_text,
                    "all_predictions": {
                        self.gesture_labels[i]: float(predictions[0][i])
                        for i in range(
                            min(len(self.gesture_labels), len(predictions[0]))
                        )
                    }
                    if len(predictions[0]) <= 10
                    else None,
                }
            else:
                # Simulate classification for demo mode
                return await self._simulate_classification()

        except Exception as e:
            logger.error(f"Gesture classification error: {e}")
            return {
                "recognized": False,
                "error": str(e),
            }

    def _prepare_model_input(self, landmarks: list) -> np.ndarray:
        """
        Prepare landmark data for model input

        Args:
            landmarks: List of landmark dictionaries

        Returns:
            np.ndarray: Normalized input array for model
        """
        # Extract coordinates
        coords = []
        for lm in landmarks:
            coords.extend(
                [
                    lm.get("x", 0),
                    lm.get("y", 0),
                    lm.get("z", 0),
                ]
            )

        # Normalize relative to wrist (first point)
        coords = np.array(coords)
        wrist = coords[:3]
        normalized = coords.copy()

        for i in range(0, len(coords), 3):
            normalized[i : i + 3] = coords[i : i + 3] - wrist

        # Reshape for model input (batch_size=1, features=63)
        return normalized.reshape(1, -1).astype(np.float32)

    async def _simulate_classification(self) -> dict:
        """
        Simulate gesture classification for demo/testing

        Returns:
            dict: Simulated classification results
        """
        import random

        # Common gestures for demo
        demo_gestures = [
            "Hello",
            "Thank You",
            "Please",
            "Good Morning",
            "Help",
            "Yes",
            "No",
            "I Love You",
        ]

        # Simulate with 70% recognition success
        if random.random() > 0.3:
            gesture = random.choice(demo_gestures)
            confidence = random.uniform(0.75, 0.98)

            return {
                "recognized": True,
                "gesture": gesture,
                "confidence": confidence,
                "translated_text": ASL_GESTURES.get(
                    gesture.lower().replace(" ", "_"), gesture
                ),
                "simulated": True,
            }
        else:
            return {
                "recognized": False,
                "gesture": None,
                "confidence": random.uniform(0.3, 0.6),
                "error": "Confidence below threshold (simulated)",
                "simulated": True,
            }

    async def load_model(self, model_path: str, model_name: str) -> bool:
        """
        Load a specific model from file

        Args:
            model_path: Path to the model file
            model_name: Name identifier for the model

        Returns:
            bool: True if loaded successfully
        """
        async with self._lock:
            try:
                await self._load_tensorflow_model(model_path)
                self.model_name = model_name
                self.model_loaded = self.model is not None
                return self.model_loaded
            except Exception as e:
                logger.error(f"Failed to load model {model_name}: {e}")
                return False

    async def unload_model(self) -> None:
        """
        Unload the current model to free memory
        """
        async with self._lock:
            if self.model is not None:
                del self.model
                self.model = None
            self.model_loaded = False
            self.model_name = None
            logger.info("Model unloaded")

    def get_model_info(self) -> dict:
        """
        Get information about the currently loaded model

        Returns:
            dict: Model information
        """
        return {
            "model_name": self.model_name,
            "model_loaded": self.model_loaded,
            "has_tensorflow_model": self.model is not None,
            "has_mediapipe": self.hands_detector is not None,
            "num_gesture_classes": len(self.gesture_labels),
            "gesture_labels": self.gesture_labels[:10],  # First 10 only
            "confidence_threshold": settings.CONFIDENCE_THRESHOLD,
        }

    async def process_frame(self, image_data: str) -> dict:
        """
        Process a single frame for gesture recognition

        This is a convenience method that combines detection and classification

        Args:
            image_data: Base64 encoded image data

        Returns:
            dict: Complete recognition results
        """
        import time

        start_time = time.time()

        try:
            # Decode base64 image
            if image_data.startswith("data:"):
                image_data = image_data.split(",")[1]

            image_bytes = base64.b64decode(image_data)

            # Detect hands
            detection_result = await self.detect_hands(image_bytes)

            if not detection_result.get("hand_detected"):
                processing_time = (time.time() - start_time) * 1000
                return {
                    "success": False,
                    "hand_detected": False,
                    "processing_time_ms": processing_time,
                    "error": detection_result.get("error", "No hand detected"),
                }

            # Classify gesture
            landmarks = detection_result.get("landmarks")
            if not landmarks:
                processing_time = (time.time() - start_time) * 1000
                return {
                    "success": False,
                    "hand_detected": True,
                    "processing_time_ms": processing_time,
                    "error": "No landmarks extracted",
                }

            classification_result = await self.classify_gesture(landmarks)

            processing_time = (time.time() - start_time) * 1000

            return {
                "success": classification_result.get("recognized", False),
                "hand_detected": True,
                "gesture": classification_result.get("gesture"),
                "confidence": classification_result.get("confidence", 0) * 100,
                "translated_text": classification_result.get("translated_text"),
                "processing_time_ms": processing_time,
                "num_hands": detection_result.get("num_hands", 1),
            }

        except Exception as e:
            processing_time = (time.time() - start_time) * 1000
            logger.error(f"Frame processing error: {e}")
            return {
                "success": False,
                "hand_detected": False,
                "processing_time_ms": processing_time,
                "error": str(e),
            }
