from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class TranscribeResponse(BaseModel):
    text: str
    language: str = ""
    confidence: float = 0.0
    duration_seconds: float = 0.0
    model_used: str = "whisper-1"
    processing_time_ms: int = 0


class AnalyzeImageResponse(BaseModel):
    description: str
    extracted_text: Optional[str] = None
    image_id: str = ""
    thumbnail_url: str = ""
    model_used: str = ""
    processing_time_ms: int = 0


class FileUploadResponse(BaseModel):
    file_id: str
    filename: str
    mime_type: str
    size_bytes: int
    pages: Optional[int] = None
    extracted_text_preview: str = ""
    total_characters: int = 0
    chunks: int = 0
    processing_time_ms: int = 0
