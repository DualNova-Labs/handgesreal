"""
Text-to-Speech Service
Handles conversion of recognized gestures to speech audio
"""

import asyncio
import os
import uuid
from typing import Optional

from loguru import logger

from app.core.config import settings


class TextToSpeechService:
    """
    Service for converting text to speech audio files

    Supports multiple TTS backends:
    - gTTS (Google Text-to-Speech) - online
    - pyttsx3 - offline
    """

    def __init__(self):
        self.audio_dir = settings.AUDIO_DIR
        self.language = settings.TTS_LANGUAGE
        self.slow = settings.TTS_SLOW
        self._gtts_available = False
        self._pyttsx3_available = False
        self._initialize_backends()

    def _initialize_backends(self) -> None:
        """
        Initialize available TTS backends
        """
        # Check for gTTS
        try:
            from gtts import gTTS

            self._gtts_available = True
            logger.info("gTTS backend available")
        except ImportError:
            logger.warning("gTTS not available")

        # Check for pyttsx3
        try:
            import pyttsx3

            self._pyttsx3_available = True
            logger.info("pyttsx3 backend available")
        except ImportError:
            logger.warning("pyttsx3 not available")

        # Create audio directory if it doesn't exist
        os.makedirs(self.audio_dir, exist_ok=True)

    async def generate_audio(
        self,
        text: str,
        language: Optional[str] = None,
        filename: Optional[str] = None,
        backend: str = "gtts",
    ) -> Optional[str]:
        """
        Generate audio file from text

        Args:
            text: Text to convert to speech
            language: Language code (default: settings.TTS_LANGUAGE)
            filename: Optional custom filename
            backend: TTS backend to use ('gtts' or 'pyttsx3')

        Returns:
            str: URL path to the generated audio file, or None if failed
        """
        if not text:
            return None

        language = language or self.language
        filename = filename or f"tts_{uuid.uuid4().hex[:8]}.mp3"
        filepath = os.path.join(self.audio_dir, filename)

        try:
            if backend == "gtts" and self._gtts_available:
                await self._generate_with_gtts(text, language, filepath)
            elif backend == "pyttsx3" and self._pyttsx3_available:
                await self._generate_with_pyttsx3(text, filepath)
            elif self._gtts_available:
                await self._generate_with_gtts(text, language, filepath)
            elif self._pyttsx3_available:
                await self._generate_with_pyttsx3(text, filepath)
            else:
                logger.error("No TTS backend available")
                return None

            # Return URL path (relative to static directory)
            return f"/static/audio/{filename}"

        except Exception as e:
            logger.error(f"TTS generation error: {e}")
            return None

    async def _generate_with_gtts(
        self,
        text: str,
        language: str,
        filepath: str,
    ) -> None:
        """
        Generate audio using Google Text-to-Speech

        Args:
            text: Text to convert
            language: Language code
            filepath: Output file path
        """
        from gtts import gTTS

        loop = asyncio.get_event_loop()

        def _generate():
            tts = gTTS(text=text, lang=language, slow=self.slow)
            tts.save(filepath)

        await loop.run_in_executor(None, _generate)
        logger.debug(f"Generated audio with gTTS: {filepath}")

    async def _generate_with_pyttsx3(
        self,
        text: str,
        filepath: str,
    ) -> None:
        """
        Generate audio using pyttsx3 (offline)

        Args:
            text: Text to convert
            filepath: Output file path
        """
        import pyttsx3

        loop = asyncio.get_event_loop()

        def _generate():
            engine = pyttsx3.init()
            engine.save_to_file(text, filepath)
            engine.runAndWait()

        await loop.run_in_executor(None, _generate)
        logger.debug(f"Generated audio with pyttsx3: {filepath}")

    async def speak_text(self, text: str) -> bool:
        """
        Speak text directly (for server-side audio playback)

        Args:
            text: Text to speak

        Returns:
            bool: True if successful
        """
        if not self._pyttsx3_available:
            logger.warning("pyttsx3 not available for direct speech")
            return False

        try:
            import pyttsx3

            loop = asyncio.get_event_loop()

            def _speak():
                engine = pyttsx3.init()
                engine.say(text)
                engine.runAndWait()

            await loop.run_in_executor(None, _speak)
            return True

        except Exception as e:
            logger.error(f"Speech error: {e}")
            return False

    def get_supported_languages(self) -> list[dict]:
        """
        Get list of supported languages for TTS

        Returns:
            list: List of language info dictionaries
        """
        # Common languages supported by gTTS
        languages = [
            {"code": "en", "name": "English"},
            {"code": "es", "name": "Spanish"},
            {"code": "fr", "name": "French"},
            {"code": "de", "name": "German"},
            {"code": "it", "name": "Italian"},
            {"code": "pt", "name": "Portuguese"},
            {"code": "ja", "name": "Japanese"},
            {"code": "ko", "name": "Korean"},
            {"code": "zh-CN", "name": "Chinese (Simplified)"},
            {"code": "ar", "name": "Arabic"},
            {"code": "hi", "name": "Hindi"},
            {"code": "ru", "name": "Russian"},
        ]
        return languages

    def cleanup_old_files(self, max_age_hours: int = 24) -> int:
        """
        Clean up old audio files

        Args:
            max_age_hours: Maximum age of files to keep

        Returns:
            int: Number of files deleted
        """
        import time

        deleted_count = 0
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600

        try:
            for filename in os.listdir(self.audio_dir):
                filepath = os.path.join(self.audio_dir, filename)

                if os.path.isfile(filepath):
                    file_age = current_time - os.path.getmtime(filepath)

                    if file_age > max_age_seconds:
                        os.remove(filepath)
                        deleted_count += 1

            logger.info(f"Cleaned up {deleted_count} old audio files")
            return deleted_count

        except Exception as e:
            logger.error(f"Cleanup error: {e}")
            return deleted_count

    def get_audio_url(self, filename: str) -> Optional[str]:
        """
        Get the URL for an existing audio file

        Args:
            filename: Name of the audio file

        Returns:
            str: URL path if file exists, None otherwise
        """
        filepath = os.path.join(self.audio_dir, filename)

        if os.path.exists(filepath):
            return f"/static/audio/{filename}"

        return None

    def delete_audio_file(self, filename: str) -> bool:
        """
        Delete a specific audio file

        Args:
            filename: Name of the file to delete

        Returns:
            bool: True if deleted successfully
        """
        try:
            filepath = os.path.join(self.audio_dir, filename)

            if os.path.exists(filepath):
                os.remove(filepath)
                return True

            return False

        except Exception as e:
            logger.error(f"Error deleting audio file: {e}")
            return False

    def get_service_status(self) -> dict:
        """
        Get TTS service status information

        Returns:
            dict: Service status information
        """
        # Count existing audio files
        audio_files = 0
        total_size = 0

        try:
            for filename in os.listdir(self.audio_dir):
                filepath = os.path.join(self.audio_dir, filename)
                if os.path.isfile(filepath):
                    audio_files += 1
                    total_size += os.path.getsize(filepath)
        except Exception:
            pass

        return {
            "gtts_available": self._gtts_available,
            "pyttsx3_available": self._pyttsx3_available,
            "default_language": self.language,
            "audio_directory": self.audio_dir,
            "cached_audio_files": audio_files,
            "cache_size_bytes": total_size,
            "cache_size_mb": round(total_size / (1024 * 1024), 2),
        }
