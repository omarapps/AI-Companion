# RFC-027: Advanced Voice — Wake Word, TTS & Voice-to-Voice

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 6

---

## Summary

This RFC defines the advanced voice capabilities: wake word detection for hands-free activation, text-to-speech for spoken responses, and a full voice-to-voice conversation mode.

---

## Motivation

Phase 3 added voice **input** (speech-to-text). Phase 6 completes the loop:
1. **Wake word** — "Hey Companion" activates listening without touching the keyboard
2. **TTS** — The companion speaks its answers naturally
3. **Voice-to-voice** — Full spoken conversation, like talking to a real assistant

---

## Design

### Why Porcupine for Wake Word

| Alternative | Why Rejected |
|---|---|
| Snowboy | Discontinued, no longer maintained |
| Mycroft Precise | Complex training, less accurate |
| Always-on Whisper | Too expensive (GPU/API), high latency |
| Browser-based (WebSpeech) | Only works in browser, unreliable |
| **Porcupine (Picovoice)** ✅ | Low CPU (~1%), accurate, custom keywords, cross-platform, free tier |

### Why Edge-TTS (Primary) + Coqui (Fallback)

| Alternative | Why Rejected |
|---|---|
| OpenAI TTS | API cost, requires internet |
| Google Cloud TTS | API cost, requires internet |
| pyttsx3 | Robotic quality, poor Arabic |
| espeak | Very robotic, not suitable |
| **Edge-TTS** ✅ (primary) | Free, excellent Arabic voices, Microsoft quality, requires internet |
| **Coqui TTS** (offline fallback) | Local, decent quality, works offline, customizable |

### Voice Pipeline Architecture

```
         ┌─────────────────────────────────────────┐
         │           Voice Pipeline                 │
         │                                         │
IDLE ────►  Wake Word Listener (always-on, ~1% CPU)│
         │       │                                 │
         │       ▼  "Hey Companion" detected       │
         │  ┌──────────┐                           │
         │  │ 🔔 Chime │  Activation sound         │
         │  └──────────┘                           │
         │       │                                 │
         │       ▼                                 │
         │  ┌────────────────┐                     │
         │  │ 🎤 Record      │  Listen for speech  │
         │  │ (VAD: detect   │  (max 30 seconds)   │
         │  │  silence to    │                     │
         │  │  stop)         │                     │
         │  └────────┬───────┘                     │
         │           ▼                             │
         │  ┌────────────────┐                     │
         │  │ Whisper STT    │  Audio → Text       │
         │  └────────┬───────┘                     │
         │           ▼                             │
         │  ┌────────────────┐                     │
         │  │ Chat Service   │  Process as normal  │
         │  │ (LLM + Memory  │  message            │
         │  │  + Tools)      │                     │
         │  └────────┬───────┘                     │
         │           ▼                             │
         │  ┌────────────────┐                     │
         │  │ TTS Engine     │  Text → Audio       │
         │  └────────┬───────┘                     │
         │           ▼                             │
         │  ┌────────────────┐                     │
         │  │ 🔊 Play Audio  │  Speak response     │
         │  └────────┬───────┘                     │
         │           ▼                             │
         │  Back to IDLE (listening for wake word) │
         └─────────────────────────────────────────┘
```

### Voice Activity Detection (VAD)

```python
class VoiceActivityDetector:
    """Detects when the user stops speaking to end recording."""
    
    def __init__(self, silence_threshold: float = 0.02, silence_duration: float = 1.5):
        self.threshold = silence_threshold
        self.silence_duration = silence_duration
    
    def is_speech(self, audio_chunk: np.ndarray) -> bool:
        rms = np.sqrt(np.mean(audio_chunk.astype(float) ** 2))
        return rms > self.threshold
    
    async def record_until_silence(self, stream) -> bytes:
        audio_buffer = []
        silence_start = None
        
        while True:
            chunk = stream.read(1024)
            audio_buffer.append(chunk)
            
            if self.is_speech(np.frombuffer(chunk, dtype=np.int16)):
                silence_start = None
            else:
                if silence_start is None:
                    silence_start = time.time()
                elif time.time() - silence_start > self.silence_duration:
                    break  # User stopped speaking
        
        return b"".join(audio_buffer)
```

### TTS with Streaming

```python
class TTSService:
    async def speak_streaming(self, text: str, language: str = "ar"):
        """Stream TTS audio for lower perceived latency."""
        # Split text into sentences for progressive playback
        sentences = self._split_sentences(text)
        
        for sentence in sentences:
            if self._is_online():
                audio = await self._edge_tts(sentence, language)
            else:
                audio = await self._coqui_tts(sentence, language)
            
            await self.audio_player.play(audio)
    
    def _split_sentences(self, text: str) -> list[str]:
        # Arabic and English sentence splitting
        return re.split(r'[.!?。؟!]\s+', text)
```

### Frontend Voice Controls

```
┌─────────────────────────────────────────┐
│  Voice Controls (in chat header)         │
│                                         │
│  🎤 [Wake Word: ON/OFF]                │
│  🔊 [Voice Replies: ON/OFF]            │
│  🗣️ [Voice Mode: Push-to-Talk / Auto]  │
│  🔈 [Volume: ████████░░ 80%]           │
│  📢 [Voice: سلمى / Jenny]             │
└─────────────────────────────────────────┘
```

---

## Decision

Use **Porcupine** for always-on wake word detection (~1% CPU). Use **Edge-TTS** (Arabic: `ar-EG-SalmaNeural`) for high-quality cloud TTS with **Coqui TTS** as offline fallback. Voice pipeline: wake word → record with VAD → Whisper STT → process → TTS → play. Sentence-level streaming TTS reduces perceived latency. Frontend provides voice mode controls with push-to-talk and auto-detect options.
