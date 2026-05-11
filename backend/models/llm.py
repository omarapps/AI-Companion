from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel


class CostTier(str, Enum):
    free = "free"
    low = "low"
    medium = "medium"
    high = "high"


class SpeedTier(str, Enum):
    fast = "fast"
    medium = "medium"
    slow = "slow"


class ModelInfo(BaseModel):
    id: str
    name: str
    provider: str
    capabilities: list[str] = ["text"]
    max_tokens: int = 128000
    is_default: bool = False
    context_window: int = 128000
    cost_tier: CostTier = CostTier.medium
    speed_tier: SpeedTier = SpeedTier.medium
    supports_streaming: bool = True
    supports_tools: bool = False
    supports_vision: bool = False
    supports_image_generation: bool = False
    supports_code_execution: bool = False
    strengths: list[str] = []
    weaknesses: list[str] = []


class ProviderConfig(BaseModel):
    name: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    models: list[ModelInfo] = []


class ProviderStatus(BaseModel):
    status: str  # "available" | "unavailable"
    latency_ms: Optional[int] = None
    error: Optional[str] = None
