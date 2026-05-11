# Phase 6 — Expansion & Advanced Features: Overview Specification

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09  
> **Depends On:** Phase 1–5

---

## 1. Executive Summary

Phase 6 transforms the companion from a **capable assistant** into a **self-evolving digital entity**. The system can now build new skills on demand, index and reason over the user's entire document library (Local RAG), work offline with local LLMs, coordinate multiple specialized AI agents for complex tasks, engage in full voice conversations, and run as a standalone desktop/mobile application.

This is the phase where the companion becomes **truly autonomous** — capable of growth, adaptation, and platform independence.

---

## 2. Scope Boundaries

| In Scope | Out of Scope |
|---|---|
| Self-building skills system (manifest + runtime) | Skill marketplace / sharing between users |
| Local RAG (document indexing + Q&A) | Cloud-hosted RAG infrastructure |
| Ollama integration (full offline mode) | Training custom models |
| Multi-agent coordination (researcher, coder, writer) | Autonomous internet agents |
| Wake word detection | Custom voice cloning |
| Text-to-speech (TTS) | Emotion detection from voice |
| Desktop app (Electron/Tauri) | Native iOS/Android apps |
| PWA for mobile | App Store distribution |
| Telegram bot integration | WhatsApp / Slack bots |
| Multi-device sync (basic) | Conflict-free replicated data types (CRDTs) |

---

## 3. Success Criteria

| # | Criterion | Measurable |
|---|---|---|
| 1 | **Skill Creation** | User says "build a weather skill" → working skill in < 2 min |
| 2 | **Local RAG** | Index 100 PDFs → ask a question → correct sourced answer in < 5s |
| 3 | **Offline Mode** | Disconnect internet → companion works with Ollama, no errors |
| 4 | **Multi-Agent** | "Research topic X, write a summary, and create a task list" → agents collaborate |
| 5 | **Wake Word** | Say "Hey Companion" → system activates mic and listens |
| 6 | **Voice Reply** | System responds with natural Arabic TTS |
| 7 | **Desktop App** | Launch companion from desktop icon, runs without browser |
| 8 | **Telegram Bot** | Message bot on Telegram → same companion responds |
| 9 | **Device Sync** | Use on PC, open on laptop → same conversations and memory |

---

## 4. System Context (Phase 6 Additions)

```
┌─────────────────────────────────────────────────────────────────────┐
│                      User's Local Machine                           │
│                                                                     │
│  ┌──────────────┐    ┌────────────────────────────────────────────┐ │
│  │  Desktop App │    │              Backend                       │ │
│  │  (Electron/  │    │                                            │ │
│  │   Tauri)     │◄──►│  ┌───────────────────────────────────────┐ │ │
│  └──────────────┘    │  │          New Phase 6 Components       │ │ │
│                      │  │                                       │ │ │
│  ┌──────────────┐    │  │  ┌─────────┐  ┌──────────────────┐   │ │ │
│  │  Telegram    │    │  │  │ Skills  │  │  RAG Engine      │   │ │ │
│  │  Bot Bridge  │◄──►│  │  │ Runtime │  │  (Local Indexer) │   │ │ │
│  └──────────────┘    │  │  └─────────┘  └──────────────────┘   │ │ │
│                      │  │                                       │ │ │
│  ┌──────────────┐    │  │  ┌─────────┐  ┌──────────────────┐   │ │ │
│  │    PWA       │    │  │  │  Agent  │  │  Voice Engine    │   │ │ │
│  │  (Mobile)    │◄──►│  │  │  Swarm  │  │  (TTS + Wake)    │   │ │ │
│  └──────────────┘    │  │  └─────────┘  └──────────────────┘   │ │ │
│                      │  │                                       │ │ │
│  ┌──────────────┐    │  │  ┌────────────────────────────────┐   │ │ │
│  │   Ollama     │◄──►│  │  │  Sync Engine (multi-device)   │   │ │ │
│  │ (Local LLM)  │    │  │  └────────────────────────────────┘   │ │ │
│  └──────────────┘    │  └───────────────────────────────────────┘ │ │
│                      └────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 5. Feature Breakdown

### 5.1 Self-Building Skills System
Build new capabilities on-the-fly via LLM-generated Python modules. Each skill has a manifest, sandboxed execution, and lifecycle management.

### 5.2 Local RAG (Knowledge Base)
Index the user's documents into a vector store. Answer questions with sourced citations from personal files — a "second brain."

### 5.3 Offline Mode (Ollama)
Full-featured companion when internet is down. Automatic switching to local LLMs, memory sync on reconnect.

### 5.4 Multi-Agent System
Specialized agents (researcher, coder, writer) collaborating on complex tasks under an orchestrator.

### 5.5 Advanced Voice
Wake word detection, natural TTS responses, full voice-to-voice conversation mode.

### 5.6 Platform Expansion
Desktop app (Electron/Tauri), Progressive Web App, Telegram bot, multi-device sync.

---

## 6. Non-Functional Requirements

### 6.1 Performance

| Metric | Target |
|---|---|
| Skill creation (LLM generation + validation) | < 30 seconds |
| RAG query (index search + answer) | < 5 seconds |
| Ollama response (7B model, local) | < 10 seconds for 100 tokens |
| Wake word detection latency | < 500ms |
| TTS generation (1 sentence) | < 2 seconds |
| Desktop app startup | < 3 seconds |
| Sync delta transfer | < 5 seconds for 1 day of data |

### 6.2 Storage

| Component | Estimate |
|---|---|
| RAG index (1000 documents) | ~2–5 GB |
| Ollama models (7B quantized) | ~4 GB per model |
| Skill files | < 1 MB per skill |
| Sync staging data | < 50 MB |

### 6.3 Resource Usage

| Component | CPU | RAM | GPU |
|---|---|---|---|
| RAG indexing (batch) | High (during indexing) | ~2 GB | Optional |
| Ollama inference | Medium–High | 4–8 GB | Recommended |
| Wake word listener | Low (always-on) | ~50 MB | No |
| TTS generation | Medium | ~500 MB | Optional |
| Desktop app (Electron) | Low | ~200 MB | No |

---

## 7. Technology Decisions

| Component | Technology | Rationale |
|---|---|---|
| Skills Runtime | Python subprocess + importlib | Sandboxed, dynamic loading |
| RAG Indexing | LangChain + ChromaDB | Mature, integrates with existing vector store |
| Document Chunking | LangChain text splitters | Configurable chunk size/overlap |
| Embeddings (RAG) | sentence-transformers (local) | Privacy-first, no API calls for indexing |
| Offline LLM | Ollama | Easy model management, REST API, cross-platform |
| Agent Framework | Custom (lightweight) | Avoid heavy deps, tailored to our needs |
| Wake Word | Porcupine (Picovoice) | Low resource, accurate, cross-platform |
| TTS | Edge-TTS / Coqui TTS | Edge: free + Arabic, Coqui: local + customizable |
| Desktop App | Tauri (primary) / Electron (fallback) | Tauri: smaller binary, less RAM than Electron |
| Telegram Bot | python-telegram-bot | Async, mature, full Telegram API |
| Sync | Custom SQLite-based change tracking | Simple, no external service needed |

---

## 8. Deliverables (6 Sprints — Open-Ended Phase)

### Sprint 1 (Weeks 1–2): Skills System
- Skill manifest format and runtime
- LLM-based skill generation
- Skill CRUD API and UI
- 3 built-in example skills

### Sprint 2 (Weeks 3–4): Local RAG
- Document indexing pipeline
- Folder scanning and watching
- RAG query endpoint
- Source citation in responses
- RAG management UI

### Sprint 3 (Weeks 5–6): Offline Mode
- Ollama integration and model management
- Automatic online/offline switching
- Memory sync on reconnect
- Offline status indicator in UI

### Sprint 4 (Weeks 7–8): Multi-Agent
- Agent base class and orchestrator
- Researcher agent (web search + summarize)
- Coder agent (code generation + execution)
- Writer agent (document creation)
- Task decomposition and delegation

### Sprint 5 (Weeks 9–10): Advanced Voice
- Wake word detection setup
- TTS integration (Arabic + English)
- Voice-to-voice conversation mode
- Voice settings UI

### Sprint 6 (Weeks 11–12): Platform Expansion
- Tauri desktop app packaging
- PWA manifest and service worker
- Telegram bot bridge
- Basic multi-device sync

---

## 9. Risk Assessment

| Risk | Impact | Probability | Mitigation |
|---|---|---|---|
| Ollama models too slow on CPU | 🟡 Medium | High | Recommend GPU, use quantized models (Q4), smaller models |
| RAG hallucination with wrong sources | 🟡 Medium | Medium | Source verification, confidence scoring, user can verify |
| Skills system security (code execution) | 🔴 High | Medium | Sandboxing, permission checks, code review before run |
| Wake word false positives | 🟡 Medium | Medium | Adjustable sensitivity, confirmation sound |
| Tauri build complexity on Windows | 🟡 Medium | Low | Fallback to Electron, CI/CD pipeline |
| Telegram API rate limiting | 🟢 Low | Low | Queue messages, respect rate limits |
| Sync conflicts between devices | 🟡 Medium | Medium | Last-write-wins with conflict log, manual resolve |
| RAG index too large for disk | 🟡 Medium | Low | Index size estimator, selective indexing, compression |

---

## 10. Future Roadmap & Aspirational Features (GAP-8, 9, 10, 11 Fix)

> **README Reference:** Lines 173–178 (External Integrations), Lines 375–393 (Future Ideas)

### 10.1 External Platform Integrations (GAP-8)

These integrations are documented for future development beyond Phase 6 core:

| Integration | Approach | Priority |
|---|---|---|
| **Slack** | Slack Bot API + RTM, similar bridge pattern to Telegram | Medium |
| **Discord** | discord.py bot, message relay to companion API | Low |
| **WhatsApp** | WhatsApp Business API or unofficial bridges (complex) | Low |
| **Notion** | Notion API — sync pages as RAG sources, create pages from tasks | Medium |
| **Trello** | Trello REST API — bidirectional task sync | Low |
| **Cloud Storage** | Google Drive / OneDrive API — index remote files for RAG | Medium |
| **Work Platforms** | Jira, Asana, Linear — task sync via REST APIs | Low |

### 10.2 Future Features Registry (GAP-9, 10, 11)

| Feature | Description | Dependencies | Estimated Effort |
|---|---|---|---|
| **Smart Home** | Integration with Home Assistant API for IoT control | Phase 4 scheduler, Phase 6 skills | Medium |
| **Geolocation** | Location-aware reminders ("remind me when I arrive at office") | Mobile PWA geolocation API | Medium |
| **Live Vision (Camera)** | Analyze camera feed on demand for context-aware assistance | Phase 3 vision pipeline | High |
| **Customizable Personality** | Adjustable tone, humor level, formality; named persona | Phase 2 system prompt | Low |
| **Developer Mode** | Constrained terminal access, code execution sandbox, git integration | Phase 5 permissions | Medium |
| **Voice Tone Analysis** | Detect user emotional state from voice prosody for adaptive responses | Phase 3 voice + ML model | High |
| **Advanced Computer Vision** | Object detection, scene understanding, video analysis | GPU + specialized models | High |
| **Emotional Intelligence** | Adapt responses to typing speed, word choice, time patterns | Phase 2 memory + Phase 4 scheduler | Medium |
| **Local API & Webhooks** | Allow external apps to push events to companion (e.g., download complete) | Phase 4 event bus | Low |
| **Auto-Journaling** | Silent daily summary of accomplishments, stored in memory | Phase 4 scheduler + Phase 2 memory | Low |

### 10.3 Service Deployment (GAP-12 — partial)

The backend runs as a persistent service on the user's OS:

| Platform | Service Method | Auto-Start |
|---|---|---|
| **Windows** | NSSM wrapper or Windows Service via `pywin32` | Task Scheduler or NSSM auto |
| **Linux** | systemd unit file | `systemctl enable companion` |
| **macOS** | launchd plist | `~/Library/LaunchAgents/` |
| **Desktop App** | Tauri manages sidecar process lifecycle | Tauri auto-start config |

```ini
# Example systemd unit (Linux)
[Unit]
Description=AI Companion Backend
After=network.target

[Service]
Type=simple
User=companion
WorkingDirectory=/opt/ai-companion
ExecStart=/opt/ai-companion/venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```
