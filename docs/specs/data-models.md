# Data Models Specification — Phase 1

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08

---

## 1. Pydantic Models (Backend)

### 1.1 Chat Models

```python
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
import uuid

class ChatMessage(BaseModel):
    """A single message in a conversation."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: Literal["system", "user", "assistant"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    model: Optional[str] = None          # Which model generated this
    provider: Optional[str] = None       # Which provider was used

class ChatOptions(BaseModel):
    """Options for LLM generation."""
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=1, le=128000)
    stream: bool = True
    top_p: Optional[float] = Field(default=None, ge=0.0, le=1.0)

class ChatRequest(BaseModel):
    """Incoming chat request from frontend."""
    message: str = Field(..., min_length=1, max_length=32000)
    model: Optional[str] = None          # Specific model to use
    conversation_id: Optional[str] = None
    history: list[ChatMessage] = Field(default_factory=list, max_length=100)
    options: ChatOptions = Field(default_factory=ChatOptions)

class TokenUsage(BaseModel):
    """Token usage statistics."""
    input_tokens: int
    output_tokens: int
    total_tokens: int

class ChatResponse(BaseModel):
    """Full chat response (non-streaming)."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: Literal["assistant"] = "assistant"
    content: str
    model: str
    provider: str
    usage: TokenUsage
    created_at: datetime = Field(default_factory=datetime.utcnow)
    duration_ms: int

class StreamEvent(BaseModel):
    """A single SSE event."""
    event: Literal["token", "metadata", "error", "done"]
    data: dict
```

### 1.2 LLM Models

```python
class ProviderStatus(BaseModel):
    """Health status of an LLM provider."""
    status: Literal["available", "unavailable", "degraded"]
    latency_ms: Optional[int] = None
    error: Optional[str] = None
    last_checked: datetime = Field(default_factory=datetime.utcnow)

class ModelCapability(str, Enum):
    TEXT = "text"
    VISION = "vision"
    CODE = "code"
    EMBEDDING = "embedding"

class ModelInfo(BaseModel):
    """Information about an available model."""
    id: str                              # e.g., "gpt-4o"
    name: str                            # e.g., "GPT-4o"
    provider: str                        # e.g., "openai"
    capabilities: list[ModelCapability]
    max_tokens: int
    is_default: bool = False
    is_local: bool = False               # Ollama models
    cost_tier: Literal["free", "low", "medium", "high"] = "medium"

class ModelListResponse(BaseModel):
    """Response for GET /api/models."""
    models: list[ModelInfo]
    default_model: str

class ProviderConfig(BaseModel):
    """Configuration for an LLM provider."""
    name: str
    api_key: Optional[str] = None        # None for local (Ollama)
    base_url: Optional[str] = None       # Custom endpoint
    models: list[str]                    # Available model IDs
    priority: int = 0                    # Higher = preferred
    timeout: int = 120                   # Seconds
    max_retries: int = 2
    enabled: bool = True
```

### 1.3 Common Models

```python
class HealthResponse(BaseModel):
    """Response for GET /api/health."""
    status: Literal["healthy", "degraded", "unhealthy"]
    version: str
    uptime_seconds: float
    providers: dict[str, ProviderStatus]

class ErrorDetail(BaseModel):
    """Structured error information."""
    code: str                            # e.g., "PROVIDER_UNAVAILABLE"
    message: str                         # Human-readable description
    details: Optional[dict] = None       # Extra context

class ErrorResponse(BaseModel):
    """Standard error response envelope."""
    error: ErrorDetail
```

---

## 2. TypeScript Types (Frontend)

```typescript
// === Chat Types ===

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;             // ISO 8601
  model?: string;
  provider?: string;
  isStreaming?: boolean;         // FE-only: currently being streamed
}

interface ChatOptions {
  temperature?: number;
  max_tokens?: number;
  stream?: boolean;
}

interface ChatRequest {
  message: string;
  model?: string;
  conversation_id?: string;
  history?: ChatMessage[];
  options?: ChatOptions;
}

interface TokenUsage {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

interface ChatResponse {
  id: string;
  role: 'assistant';
  content: string;
  model: string;
  provider: string;
  usage: TokenUsage;
  created_at: string;
  duration_ms: number;
}

// === SSE Event Types ===

interface SSETokenEvent {
  content: string;
  index: number;
}

interface SSEMetadataEvent {
  model: string;
  provider: string;
}

interface SSEDoneEvent {
  total_tokens: TokenUsage;
  duration_ms: number;
  model: string;
}

interface SSEErrorEvent {
  code: string;
  message: string;
}

// === Model Types ===

type ModelCapability = 'text' | 'vision' | 'code' | 'embedding';

interface ModelInfo {
  id: string;
  name: string;
  provider: string;
  capabilities: ModelCapability[];
  max_tokens: number;
  is_default: boolean;
  is_local: boolean;
  cost_tier: 'free' | 'low' | 'medium' | 'high';
}

interface ModelListResponse {
  models: ModelInfo[];
  default_model: string;
}

// === Common Types ===

interface HealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy';
  version: string;
  uptime_seconds: number;
  providers: Record<string, ProviderStatus>;
}

interface ProviderStatus {
  status: 'available' | 'unavailable' | 'degraded';
  latency_ms?: number;
  error?: string;
}

interface ApiError {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
}
```

---

## 3. Configuration Schema

```python
class AppConfig(BaseSettings):
    """Application configuration loaded from environment."""
    
    # General
    APP_NAME: str = "Personal AI Companion"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]
    
    # LLM Providers
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    
    # Model Defaults
    DEFAULT_MODEL: str = "gpt-4o"
    DEFAULT_TEMPERATURE: float = 0.7
    DEFAULT_MAX_TOKENS: int = 4096
    
    # Fallback Chain (comma-separated model IDs)
    FALLBACK_CHAIN: str = "gpt-4o,claude-sonnet-4-20250514,llama3"
    
    # Limits
    MAX_MESSAGE_LENGTH: int = 32000
    MAX_HISTORY_MESSAGES: int = 100
    REQUEST_TIMEOUT: int = 120
    MAX_REQUESTS_PER_MINUTE: int = 60

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
```

---

## 4. Environment Variables (.env.example)

```bash
# ============================================
# Personal AI Companion — Configuration
# ============================================

# General
APP_NAME="Personal AI Companion"
DEBUG=true
LOG_LEVEL=DEBUG

# === LLM Provider API Keys ===
# At least ONE provider must be configured
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=
OLLAMA_BASE_URL=http://localhost:11434

# === Model Configuration ===
DEFAULT_MODEL=gpt-4o
DEFAULT_TEMPERATURE=0.7
DEFAULT_MAX_TOKENS=4096
FALLBACK_CHAIN=gpt-4o,claude-sonnet-4-20250514

# === Server ===
HOST=0.0.0.0
PORT=8000
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```
