# RFC-011: Voice Input Pipeline & STT Strategy

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 3

---

## Summary

This RFC defines the end-to-end voice input strategy: how audio is captured in the browser, transmitted to the backend, transcribed to text, and injected into the chat flow.

---

## Motivation

Voice is the most natural input method. For a "digital companion" to feel real, the user should be able to simply **talk** to it. Key requirements:
1. Arabic voice support with high accuracy
2. Low latency (< 5 seconds from speech-end to text)
3. Works in all modern browsers
4. Privacy option (local transcription if desired)

---

## Design

### Recording Strategy: Record-Then-Send

```
                Not real-time streaming
User speaks ──► Record locally ──► Send complete audio ──► Transcribe
               (MediaRecorder)    (after user stops)      (Whisper)
```

**Why not real-time streaming?**
- Whisper works best with complete audio segments
- Simpler implementation, more reliable
- Lower cost (one API call per recording)
- Real-time STT streaming is for Phase 6 (voice-to-voice)

### Provider Selection

| Provider | When to Use |
|---|---|
| OpenAI Whisper API | Default — best accuracy, best Arabic, fast |
| Local Whisper (whisper.cpp) | When offline, or when privacy is needed |
| Google Speech-to-Text | Future alternative for real-time streaming |

### Audio Format Decision

| Factor | Decision | Rationale |
|---|---|---|
| Recording format | WebM/Opus | Best browser support, good compression |
| Server conversion | WAV 16kHz mono | Whisper optimal format |
| Converter | ffmpeg | Fast, reliable, cross-platform |

### Silence Detection

Auto-stop recording after 3 seconds of silence to improve UX:

```typescript
function detectSilence(analyser: AnalyserNode, threshold: number = 10): boolean {
  const data = new Uint8Array(analyser.frequencyBinCount);
  analyser.getByteFrequencyData(data);
  const average = data.reduce((sum, val) => sum + val, 0) / data.length;
  return average < threshold;
}
```

### Error Handling

| Scenario | User Experience |
|---|---|
| Mic permission denied | Toast: "Microphone access needed. Click 🎤 to enable" |
| No audio detected | Toast: "No sound detected. Please check your microphone" |
| Transcription fails | Toast: "Couldn't understand audio. Try again or type instead" |
| Network error (API) | Auto-fallback to local Whisper if available |
| Audio too long (>5min) | Stop recording, show warning, transcribe what was recorded |

---

## Decision

Use **MediaRecorder API** for browser recording, **OpenAI Whisper API** as primary STT, with **local Whisper fallback**. Record complete segments (not streaming). Auto-detect silence for UX. Convert to WAV 16kHz via ffmpeg before transcription.
