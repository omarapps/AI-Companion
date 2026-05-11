# Multi-Agent, Voice & Platform Expansion Specification — Phase 6

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09

---

## 1. Multi-Agent System

### 1.1 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Agent Orchestrator                     │
│                                                         │
│  User: "Research AI trends, write a summary report"     │
│                      │                                  │
│              ┌───────▼───────┐                          │
│              │  Task Planner │  (LLM decomposes task)   │
│              └───────┬───────┘                          │
│                      │                                  │
│          ┌───────────┼───────────┐                      │
│          ▼           ▼           ▼                      │
│   ┌────────────┐ ┌────────┐ ┌──────────┐              │
│   │ Researcher │ │ Writer │ │  Coder   │              │
│   │   Agent    │ │ Agent  │ │  Agent   │              │
│   └─────┬──────┘ └───┬────┘ └────┬─────┘              │
│         │            │           │                      │
│         ▼            ▼           ▼                      │
│   [Web search,  [Draft docs, [Generate,                │
│    summarize]    format]     execute code]              │
│         │            │           │                      │
│         └────────────┼───────────┘                      │
│                      ▼                                  │
│              ┌───────────────┐                          │
│              │  Result Merge │                          │
│              └───────┬───────┘                          │
│                      ▼                                  │
│              Final response to user                     │
└─────────────────────────────────────────────────────────┘
```

### 1.2 Agent Base Class

```python
class AgentRole(str, Enum):
    RESEARCHER = "researcher"
    WRITER = "writer"
    CODER = "coder"
    ANALYST = "analyst"

class AgentTask(BaseModel):
    id: str = Field(default_factory=generate_id)
    role: AgentRole
    instruction: str
    context: dict = {}
    dependencies: list[str] = []     # Task IDs that must complete first
    status: Literal["pending", "running", "done", "failed"] = "pending"
    result: Optional[str] = None

class BaseAgent(ABC):
    role: AgentRole
    system_prompt: str
    tools: list[str] = []
    
    @abstractmethod
    async def execute(self, task: AgentTask, context: dict) -> str:
        pass

class ResearcherAgent(BaseAgent):
    role = AgentRole.RESEARCHER
    system_prompt = """You are a research agent. Search the web, gather information,
    and provide comprehensive summaries with sources."""
    tools = ["web_search", "read_url", "summarize"]

class WriterAgent(BaseAgent):
    role = AgentRole.WRITER
    system_prompt = """You are a writing agent. Create well-structured documents,
    reports, and summaries in Arabic or English as requested."""
    tools = ["format_document", "translate"]

class CoderAgent(BaseAgent):
    role = AgentRole.CODER
    system_prompt = """You are a coding agent. Generate, review, and execute code.
    Always prioritize safety and correctness."""
    tools = ["generate_code", "execute_code", "review_code"]
```

### 1.3 Orchestrator

```python
class AgentOrchestrator:
    async def decompose_and_execute(self, user_request: str, user: User) -> str:
        # Step 1: Plan tasks
        plan = await self._plan_tasks(user_request)
        
        # Step 2: Execute tasks respecting dependencies
        results = {}
        for task in self._topological_sort(plan.tasks):
            # Wait for dependencies
            dep_context = {dep: results[dep] for dep in task.dependencies if dep in results}
            
            agent = self._get_agent(task.role)
            task.status = "running"
            
            try:
                result = await agent.execute(task, {**task.context, **dep_context})
                task.result = result
                task.status = "done"
                results[task.id] = result
            except Exception as e:
                task.status = "failed"
                task.result = str(e)
        
        # Step 3: Merge results
        final = await self._merge_results(user_request, results)
        return final
```

---

## 2. Advanced Voice

### 2.1 Wake Word Detection

```python
import pvporcupine

class WakeWordDetector:
    def __init__(self, keyword: str = "hey companion"):
        self.porcupine = pvporcupine.create(
            access_key=config.PICOVOICE_KEY,
            keywords=[keyword],
            sensitivities=[0.5],
        )
        self._running = False
    
    async def start_listening(self):
        self._running = True
        pa = pyaudio.PyAudio()
        stream = pa.open(
            rate=self.porcupine.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=self.porcupine.frame_length,
        )
        
        while self._running:
            pcm = stream.read(self.porcupine.frame_length)
            pcm = struct.unpack_from("h" * self.porcupine.frame_length, pcm)
            
            keyword_index = self.porcupine.process(pcm)
            if keyword_index >= 0:
                await self.on_wake_word_detected()
    
    async def on_wake_word_detected(self):
        # Play activation sound
        await play_sound("assets/sounds/activation.wav")
        # Start recording for STT
        await voice_service.start_recording()
```

### 2.2 Text-to-Speech

```python
import edge_tts

class TTSService:
    async def speak(self, text: str, language: str = "ar") -> bytes:
        voice = "ar-EG-SalmaNeural" if language == "ar" else "en-US-JennyNeural"
        
        communicate = edge_tts.Communicate(text, voice)
        audio_data = b""
        
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data += chunk["data"]
        
        return audio_data
    
    async def speak_and_play(self, text: str, language: str = "ar"):
        audio = await self.speak(text, language)
        await self.audio_player.play(audio)
```

### 2.3 Voice-to-Voice Flow

```
Wake Word detected → "activation sound" →
    Record speech → Whisper STT → Text →
    Process (LLM + tools) → Response text →
    Edge-TTS → Audio → Play response →
    Continue listening for follow-up
```

---

## 3. Platform Expansion

### 3.1 Desktop App (Tauri)

```
┌─────────────────────────────────────┐
│          Tauri Desktop App           │
│                                     │
│  ┌─────────────────────────────┐    │
│  │  WebView (Frontend React)   │    │
│  │  Same UI as browser version │    │
│  └─────────────┬───────────────┘    │
│                │                    │
│  ┌─────────────▼───────────────┐    │
│  │  Tauri Backend (Rust)       │    │
│  │  • System tray icon         │    │
│  │  • Auto-start on boot       │    │
│  │  • Native file dialogs      │    │
│  │  • OS notifications         │    │
│  └─────────────┬───────────────┘    │
│                │                    │
│  ┌─────────────▼───────────────┐    │
│  │  Python Backend (sidecar)   │    │
│  │  FastAPI runs as subprocess │    │
│  └─────────────────────────────┘    │
└─────────────────────────────────────┘
```

### 3.2 PWA (Progressive Web App)

```json
// manifest.json
{
  "name": "AI Companion - رفيقك الرقمي",
  "short_name": "AI Companion",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#0f172a",
  "theme_color": "#6366f1",
  "icons": [
    { "src": "/icons/192.png", "sizes": "192x192", "type": "image/png" },
    { "src": "/icons/512.png", "sizes": "512x512", "type": "image/png" }
  ]
}
```

### 3.3 Telegram Bot Bridge

```python
from telegram.ext import ApplicationBuilder, MessageHandler, filters

class TelegramBridge:
    def __init__(self, token: str, companion_api_url: str):
        self.api_url = companion_api_url
        self.app = ApplicationBuilder().token(token).build()
        self.app.add_handler(MessageHandler(filters.TEXT, self.handle_message))
    
    async def handle_message(self, update, context):
        user_msg = update.message.text
        telegram_id = str(update.effective_user.id)
        
        # Forward to companion API
        async with aiohttp.ClientSession() as session:
            resp = await session.post(
                f"{self.api_url}/api/chat",
                json={"message": user_msg, "source": "telegram", "external_id": telegram_id},
                cookies={"session_token": await self._get_session(telegram_id)},
            )
            data = await resp.json()
        
        await update.message.reply_text(data["response"])
```

### 3.4 Multi-Device Sync

```python
class SyncEngine:
    """SQLite-based change tracking for multi-device sync."""
    
    async def get_changes_since(self, last_sync: datetime) -> list[ChangeRecord]:
        return await self.db.fetchall("""
            SELECT * FROM sync_changelog 
            WHERE timestamp > ? ORDER BY timestamp ASC
        """, [last_sync])
    
    async def apply_changes(self, changes: list[ChangeRecord]):
        for change in changes:
            if change.operation == "insert":
                await self.db.execute(change.sql, change.params)
            elif change.operation == "update":
                # Last-write-wins strategy
                await self.db.execute(change.sql, change.params)
```

```sql
CREATE TABLE sync_changelog (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name  TEXT NOT NULL,
    record_id   TEXT NOT NULL,
    operation   TEXT NOT NULL,   -- insert/update/delete
    data        TEXT,            -- JSON snapshot
    device_id   TEXT NOT NULL,
    timestamp   DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sync_devices (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    last_sync   DATETIME,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 4. API Endpoints

### Multi-Agent

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/agents/execute` | Execute multi-agent task |
| GET | `/api/agents/tasks/{id}` | Get task status |
| GET | `/api/agents/history` | Execution history |

### Voice

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/voice/tts` | Text-to-speech |
| GET | `/api/voice/wake-word/status` | Wake word listener status |
| POST | `/api/voice/wake-word/toggle` | Enable/disable wake word |

### Platform

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/sync/changes` | Get changes since timestamp |
| POST | `/api/sync/apply` | Apply remote changes |
| POST | `/api/sync/register-device` | Register device for sync |
| GET | `/api/telegram/status` | Telegram bot status |

---

## 5. Configuration

```bash
# Multi-Agent
AGENTS_ENABLED=true
AGENT_MAX_CONCURRENT=3
AGENT_TASK_TIMEOUT=120

# Voice
WAKE_WORD_ENABLED=false
PICOVOICE_KEY=
TTS_ENGINE=edge-tts               # edge-tts / coqui
TTS_VOICE_AR=ar-EG-SalmaNeural
TTS_VOICE_EN=en-US-JennyNeural
VOICE_ACTIVATION_SOUND=true

# Telegram
TELEGRAM_ENABLED=false
TELEGRAM_BOT_TOKEN=

# Sync
SYNC_ENABLED=false
DEVICE_ID=                         # Auto-generated on first run
SYNC_INTERVAL_MINUTES=5
```
