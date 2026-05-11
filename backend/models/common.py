from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from backend.models.llm import ProviderStatus


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[dict] = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: str
    version: str
    uptime_seconds: float
    providers: dict[str, ProviderStatus]
