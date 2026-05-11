# RFC-005: Configuration, Secrets & Security

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 1 (foundation), Phase 5 (full governance)

---

## Summary

This RFC defines how the system manages configuration, API keys, secrets, and security boundaries in a local-first application.

---

## Motivation

The system handles sensitive API keys for OpenAI, Anthropic, Google, etc. As a local-first app, the threat model differs from cloud apps, but security still matters:
- API keys must not leak to git or logs
- Configuration must be validated at startup
- Errors from bad config must be clear and actionable

---

## Design

### Configuration Layers

```
┌─────────────────────────────────┐
│ 1. Environment Variables        │ ← Highest priority (Docker, CI)
├─────────────────────────────────┤
│ 2. .env File                    │ ← Primary for local dev
├─────────────────────────────────┤
│ 3. config.yaml (optional)       │ ← Complex non-secret settings
├─────────────────────────────────┤
│ 4. Code Defaults                │ ← Lowest priority (fallback)
└─────────────────────────────────┘
```

### Implementation

```python
from pydantic_settings import BaseSettings
from typing import Optional

class AppConfig(BaseSettings):
    """All config loaded and validated at startup."""
    
    # ─── General ─────────────────────────
    APP_NAME: str = "Personal AI Companion"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"        # "json" or "text"
    
    # ─── Server ──────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173"
    
    # ─── LLM API Keys ───────────────────
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    
    # ─── Model Defaults ─────────────────
    DEFAULT_MODEL: str = "gpt-4o"
    FALLBACK_CHAIN: str = "gpt-4o,claude-sonnet-4-20250514"
    DEFAULT_TEMPERATURE: float = 0.7
    DEFAULT_MAX_TOKENS: int = 4096
    
    # ─── Safety Limits ───────────────────
    MAX_MESSAGE_LENGTH: int = 32000
    MAX_HISTORY_MESSAGES: int = 100
    REQUEST_TIMEOUT: int = 120
    MAX_REQUESTS_PER_MINUTE: int = 60
    
    # ─── Data Paths ──────────────────────
    DATA_DIR: str = "./data"
    LOG_DIR: str = "./data/logs"
    
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
```

### Startup Validation

```python
def validate_config(config: AppConfig) -> list[str]:
    """Validate config at startup. Returns list of warnings."""
    warnings = []
    errors = []
    
    # At least one LLM provider must be configured
    has_provider = any([
        config.OPENAI_API_KEY,
        config.ANTHROPIC_API_KEY,
        config.GOOGLE_API_KEY,
    ])
    
    if not has_provider:
        # Check if Ollama is available
        if not is_ollama_running(config.OLLAMA_BASE_URL):
            errors.append(
                "No LLM provider configured. Set at least one API key "
                "or ensure Ollama is running."
            )
    
    # Validate API key formats
    if config.OPENAI_API_KEY and not config.OPENAI_API_KEY.startswith("sk-"):
        warnings.append("OPENAI_API_KEY doesn't match expected format (sk-...)")
    
    if config.ANTHROPIC_API_KEY and not config.ANTHROPIC_API_KEY.startswith("sk-ant-"):
        warnings.append("ANTHROPIC_API_KEY doesn't match expected format (sk-ant-...)")
    
    if errors:
        raise ConfigurationError("\n".join(errors))
    
    return warnings
```

---

## Secrets Management

### Phase 1: `.env` File

Simple and sufficient for local-only usage:

```bash
# .env (gitignored)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
```

### Phase 5 Upgrade Path: OS Keyring

```python
import keyring

# Store
keyring.set_password("personal-ai-companion", "OPENAI_API_KEY", "sk-...")

# Retrieve
key = keyring.get_password("personal-ai-companion", "OPENAI_API_KEY")
```

This stores keys in:
- **Windows:** Windows Credential Manager
- **macOS:** Keychain
- **Linux:** Secret Service (GNOME Keyring / KWallet)

### What Goes Where

| Secret Type | Storage | Committed to Git |
|---|---|---|
| API keys | `.env` (Phase 1), Keyring (Phase 5) | ❌ Never |
| Default model | `.env` or `config.yaml` | ✅ (non-secret) |
| User preferences | SQLite DB (Phase 2) | ❌ |
| Session tokens | Memory only | ❌ |

---

## Security Boundaries

### Network Security

```
                  ┌──────────────────────────┐
                  │     User's Machine       │
                  │                          │
  Allowed:        │  Frontend ←→ Backend     │
  localhost only  │  (5173)      (8000)      │
                  │                          │
                  └──────────┬───────────────┘
                             │
  Allowed:                   │ HTTPS (outbound only)
  Outbound only              │
                             ▼
                  ┌──────────────────────────┐
                  │   LLM Provider APIs      │
                  │   api.openai.com         │
                  │   api.anthropic.com      │
                  └──────────────────────────┘
```

**Rules:**
1. Backend listens on `localhost` only (no external access)
2. CORS limited to known local origins
3. No inbound connections from internet
4. Outbound only to configured LLM API endpoints

### Input Sanitization

```python
# All user inputs are validated by Pydantic
# Additional checks:
def sanitize_message(message: str) -> str:
    # Enforce max length
    if len(message) > MAX_MESSAGE_LENGTH:
        raise ValidationError(f"Message exceeds {MAX_MESSAGE_LENGTH} characters")
    
    # Strip null bytes
    message = message.replace('\x00', '')
    
    return message
```

### API Key Safety in Logs

```python
# Never log API keys
def redact_config(config: dict) -> dict:
    """Redact sensitive values for logging."""
    sensitive_keys = {"API_KEY", "SECRET", "PASSWORD", "TOKEN"}
    return {
        k: "***REDACTED***" if any(s in k.upper() for s in sensitive_keys) else v
        for k, v in config.items()
    }
```

---

## .gitignore Requirements

```gitignore
# Secrets
.env
*.key
*.pem

# Data
data/
*.db
*.sqlite

# Logs
*.log
logs/

# Python
__pycache__/
*.pyc
.venv/
venv/

# Node
node_modules/
dist/

# IDE
.vscode/
.idea/
```

---

## Decision

Use **Pydantic Settings + `.env`** for Phase 1 configuration. Validate all config at startup with clear error messages. Plan migration path to OS keyring for Phase 5. All API keys are redacted from logs at every layer.
