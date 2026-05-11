from __future__ import annotations

import time

from fastapi import APIRouter
from backend.models.common import HealthResponse
from backend.models.llm import ProviderStatus
from backend.config import AppConfig

router = APIRouter()
_start_time = time.time()


@router.get("/api/health", response_model=HealthResponse)
async def health_check():
    config = AppConfig()
    providers: dict[str, ProviderStatus] = {}

    if config.OPENAI_API_KEY:
        providers["openai"] = ProviderStatus(status="available")
    else:
        providers["openai"] = ProviderStatus(status="unavailable", error="Not configured")

    if config.ANTHROPIC_API_KEY:
        providers["anthropic"] = ProviderStatus(status="available")
    else:
        providers["anthropic"] = ProviderStatus(status="unavailable", error="Not configured")

    providers["ollama"] = ProviderStatus(status="unavailable", error="Not checked in Phase 1")

    return HealthResponse(
        status="healthy",
        version=config.APP_VERSION,
        uptime_seconds=time.time() - _start_time,
        providers=providers,
    )
