# Phase 3 — Voice & Multimedia: Overview Specification

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08  
> **Depends On:** Phase 1 (Foundation), Phase 2 (Memory & Persistence)

---

## 1. Executive Summary

Phase 3 extends the companion beyond text-only interaction. Users can **speak** to the system, **upload images** for analysis, and **share documents** for summarization — transforming the companion into a truly multimodal assistant. The system intelligently routes each input type to the most capable LLM provider.

---

## 2. Scope Boundaries

| In Scope | Out of Scope |
|---|---|
| Voice recording in browser (WebRTC) | Wake word / always-listening (Phase 6) |
| Speech-to-Text via Whisper (API + local) | Text-to-Speech / voice replies (Phase 6) |
| Image upload and Vision model analysis | Real-time camera/screen sharing (Phase 6) |
| OCR text extraction from images | Advanced computer vision (Phase 6) |
| PDF, Word, TXT, MD file reading | Excel / CSV parsing (Phase 4) |
| File chunking for large documents | Full document RAG indexing (Phase 6) |
| Drag & Drop upload UI | File editing / creation |
| Screenshot paste support | Clipboard monitoring |
| Attachment preview before send | |

---

## 3. Success Criteria

| # | Criterion | Measurable |
|---|---|---|
| 1 | **Voice Input** | Press mic button, speak in Arabic, system transcribes and responds correctly |
| 2 | **Image Analysis** | Upload a photo, ask "ما في الصورة؟", get accurate description |
| 3 | **OCR** | Upload screenshot with Arabic text, system extracts text correctly |
| 4 | **PDF Summary** | Upload 20-page PDF, ask "لخصه لي", get coherent summary |
| 5 | **Word Docs** | Upload .docx file, ask questions about its content |
| 6 | **Drag & Drop** | Drag a file onto the chat area, it attaches and previews |
| 7 | **Multi-input** | Send voice + image in same message, system handles both |
| 8 | **Performance** | Voice transcription < 5s, image analysis < 10s, PDF processing < 15s |

---

## 4. System Context (Phase 3 Additions)

```
┌────────────────────────────────────────────────────────────┐
│                   User's Local Machine                      │
│                                                             │
│  ┌──────────────┐           ┌────────────────────────────┐ │
│  │   Frontend    │           │         Backend            │ │
│  │              │           │                            │ │
│  │ + Voice Rec  │  HTTP +   │ ┌────────────────────────┐ │ │
│  │   (WebRTC)   │  Upload   │ │   MediaProcessor ←NEW  │ │ │
│  │ + Image Drop │──────────►│ │                        │ │ │
│  │ + File Drop  │           │ │ ┌──────┐ ┌─────────┐  │ │ │
│  │ + Paste      │           │ │ │Whisper│ │ Vision  │  │ │ │
│  │              │           │ │ │ STT   │ │ Router  │  │ │ │
│  └──────────────┘           │ │ └──────┘ └─────────┘  │ │ │
│                             │ │ ┌──────┐ ┌─────────┐  │ │ │
│                             │ │ │ File │ │  OCR    │  │ │ │
│                             │ │ │Parser│ │ Engine  │  │ │ │
│                             │ │ └──────┘ └─────────┘  │ │ │
│                             │ └────────────────────────┘ │ │
│                             └────────────────────────────┘ │
└────────────────────────────────────────────────────────────┘
```

---

## 5. Input Types & Processing Pipeline

```
┌──────────┐     ┌──────────────┐     ┌───────────────┐     ┌──────────┐
│  Input   │────►│  Validator   │────►│  Processor    │────►│  Context │
│  (file)  │     │  (type/size) │     │  (per type)   │     │ Injector │
└──────────┘     └──────────────┘     └───────────────┘     └──────────┘

Input Types:
  🎤 Audio → Whisper STT → Text transcript → Chat context
  🖼️ Image → Vision model → Description/OCR → Chat context
  📄 File  → Parser → Extracted text → Chunked → Chat context
  📋 Paste → Type detect → Route to above pipeline
```

---

## 6. Supported File Types

| Category | Extensions | Parser | Max Size |
|---|---|---|---|
| **Text** | `.txt`, `.md`, `.csv`, `.json`, `.log` | Direct read (UTF-8) | 10 MB |
| **PDF** | `.pdf` | PyMuPDF (fitz) | 50 MB |
| **Word** | `.docx` | python-docx | 25 MB |
| **Images** | `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.bmp` | Vision API + Pillow | 20 MB |
| **Audio** | `.mp3`, `.wav`, `.ogg`, `.webm`, `.m4a` | Whisper STT | 25 MB |

**Rejected types** return a clear error: "File type `.exe` is not supported."

---

## 7. Non-Functional Requirements

### 7.1 Performance

| Metric | Target |
|---|---|
| Voice recording start latency | < 200ms |
| Whisper transcription (30s audio) | < 5s (API), < 15s (local) |
| Image upload + Vision analysis | < 10s |
| PDF parsing (20 pages) | < 3s |
| Word parsing | < 2s |
| File upload progress feedback | Real-time % indicator |

### 7.2 Storage

| Item | Location | Retention |
|---|---|---|
| Uploaded files | `data/uploads/{date}/` | 30 days (configurable) |
| Audio recordings | `data/uploads/audio/` | 7 days (privacy) |
| Extracted text | SQLite (message metadata) | Permanent |
| Image thumbnails | `data/uploads/thumbnails/` | With original |

### 7.3 Limits

| Limit | Value | Rationale |
|---|---|---|
| Max file size | 50 MB | Prevents memory issues |
| Max files per message | 5 | UI/UX clarity |
| Max audio recording | 5 minutes | API limits + cost |
| Max image resolution | 4096×4096 | Vision API limits |
| Concurrent uploads | 3 | Bandwidth management |

---

## 8. Technology Decisions

| Component | Technology | Rationale |
|---|---|---|
| Speech-to-Text | OpenAI Whisper API (primary) + whisper.cpp (local fallback) | Best accuracy, Arabic support |
| Vision | GPT-4o Vision (primary), Gemini Pro Vision (fallback) | Native multimodal, high quality |
| PDF Parsing | PyMuPDF (fitz) | Fast, handles complex layouts, extracts images |
| Word Parsing | python-docx | Standard library for .docx |
| Image Processing | Pillow (PIL) | Resize, thumbnail, format conversion |
| Audio Recording (FE) | MediaRecorder API (WebRTC) | Browser-native, no plugins |
| File Upload (FE) | Native fetch + FormData | No extra deps |

---

## 9. Deliverables Checklist

### Sprint 1 (Days 1–5): Voice Input Pipeline
- [ ] Backend: Whisper API integration
- [ ] Backend: Audio file upload endpoint
- [ ] Backend: Local Whisper fallback (optional)
- [ ] Frontend: Microphone recording button
- [ ] Frontend: Recording timer & waveform visualization
- [ ] Integration: Voice → text → chat flow

### Sprint 2 (Days 6–10): Image & Vision
- [ ] Backend: Image upload endpoint
- [ ] Backend: Vision model routing (GPT-4o / Gemini)
- [ ] Backend: OCR text extraction
- [ ] Backend: Image resizing & thumbnail generation
- [ ] Frontend: Image upload & paste support
- [ ] Frontend: Image preview in chat bubbles

### Sprint 3 (Days 11–15): Document Processing & UI Polish
- [ ] Backend: PDF parser with page-by-page extraction
- [ ] Backend: Word document parser
- [ ] Backend: Text file reader
- [ ] Backend: Smart chunking for large documents
- [ ] Frontend: Drag & Drop zone
- [ ] Frontend: File preview cards
- [ ] Frontend: Upload progress indicator
- [ ] Frontend: Attachment management (remove before send)
- [ ] End-to-end testing all input types

---

## 10. Risk Assessment

| Risk | Impact | Probability | Mitigation |
|---|---|---|---|
| Whisper API cost for heavy voice usage | 🟡 Medium | Medium | Local Whisper fallback, audio length limits |
| Vision API cost per image | 🟡 Medium | Medium | Image resizing before send, daily cost cap |
| Large PDF causes memory spike | 🟡 Medium | Medium | Stream processing, page limits |
| Arabic OCR accuracy issues | 🟡 Medium | Medium | Use Vision models (not traditional OCR) |
| Browser mic permission denied | 🟢 Low | Medium | Clear permission prompt, fallback to file upload |
| Audio format incompatibility | 🟢 Low | Low | Server-side format conversion with ffmpeg |
