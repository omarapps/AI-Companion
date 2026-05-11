from __future__ import annotations

from pydantic import BaseModel

from fastapi import APIRouter

from backend.config import AppConfig
from backend.core.model_registry import get_model_registry
from backend.core.smart_router import SmartRouter

router = APIRouter()

PROVIDER_KEY_MAP: dict[str, str] = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "google": "GOOGLE_API_KEY",
    "ollama": "",  # no key needed
}


class SuggestRequest(BaseModel):
    message: str
    preferred_provider: str | None = None
    has_image: bool = False


class SuggestResponse(BaseModel):
    model_id: str
    model_name: str
    provider: str
    task_type: str
    reason: str


@router.get("/api/models")
async def list_models():
    config = AppConfig()
    registry = get_model_registry()

    available = []
    default_model = registry.get_default_id()

    for m in registry.get_all():
        env_key = PROVIDER_KEY_MAP.get(m.provider, "")
        if env_key and not getattr(config, env_key, None):
            continue
        available.append(m.model_dump())

    # Pick first available model as default if current default isn't available
    default_ids = {m["id"] for m in available}
    if default_model not in default_ids and available:
        default_model = available[0]["id"]

    return {
        "models": available,
        "default_model": default_model,
    }


@router.post("/api/models/suggest", response_model=SuggestResponse)
async def suggest_model(req: SuggestRequest):
    router = SmartRouter()
    model, task_type = router.suggest_model(
        req.message,
        preferred_provider=req.preferred_provider,
        has_image=req.has_image,
    )
    reason = router.get_suggestion_reason(task_type, model)
    return SuggestResponse(
        model_id=model.id,
        model_name=model.name,
        provider=model.provider,
        task_type=task_type.value,
        reason=reason,
    )
