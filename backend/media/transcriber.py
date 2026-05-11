from __future__ import annotations

import time
from pathlib import Path
from typing import Optional

import openai

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class TranscriptionResult:
    def __init__(self, text: str, language: str = "", duration: float = 0.0, segments: Optional[list] = None):
        self.text = text
        self.language = language
        self.duration = duration
        self.segments = segments or []


class Transcriber:
    def __init__(self, config: AppConfig):
        self.config = config

    async def transcribe(self, audio_path: str, language: Optional[str] = None) -> TranscriptionResult:
        provider = self.config.WHISPER_PROVIDER
        if provider == "api":
            return await self._transcribe_api(audio_path, language)
        return await self._transcribe_local(audio_path, language)

    async def _transcribe_api(self, audio_path: str, language: Optional[str] = None) -> TranscriptionResult:
        client = openai.AsyncOpenAI(api_key=self.config.OPENAI_API_KEY)
        with open(audio_path, "rb") as f:
            kwargs = {
                "model": self.config.WHISPER_MODEL,
                "file": f,
                "response_format": "verbose_json",
            }
            if language:
                kwargs["language"] = language
            response = await client.audio.transcriptions.create(**kwargs)
        return TranscriptionResult(
            text=response.text,
            language=getattr(response, "language", language or ""),
            duration=getattr(response, "duration", 0.0),
            segments=list(getattr(response, "segments", [])),
        )

    async def _transcribe_local(self, audio_path: str, language: Optional[str] = None) -> TranscriptionResult:
        try:
            import whisper
        except ImportError:
            logger.error("local_whisper_not_installed")
            return TranscriptionResult(text="", language="", duration=0.0)

        model_name = self.config.WHISPER_LOCAL_MODEL
        start = time.time()
        model = whisper.load_model(model_name)
        result = model.transcribe(audio_path, language=language or None)
        elapsed = time.time() - start
        logger.info("local_transcription_complete", model=model_name, duration_seconds=round(elapsed, 2))
        return TranscriptionResult(
            text=result.get("text", ""),
            language=result.get("language", ""),
            duration=result.get("duration", 0.0),
            segments=result.get("segments", []),
        )
