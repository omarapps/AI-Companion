from __future__ import annotations

from typing import Any

SENSITIVE_KEYS = {"API_KEY", "SECRET", "PASSWORD", "TOKEN", "PRIVATE_KEY"}


def redact_config(config: dict[str, Any]) -> dict[str, Any]:
    return {
        k: "***REDACTED***" if any(s in k.upper() for s in SENSITIVE_KEYS) else v
        for k, v in config.items()
    }


def validate_api_key(key: str, provider: str) -> str | None:
    if provider == "openai":
        if key.startswith("sk-"):
            return None
        return "OpenAI API key should start with 'sk-'"
    if provider == "anthropic":
        if key.startswith("sk-ant-"):
            return None
        return "Anthropic API key should start with 'sk-ant-'"
    return None
