# Voice Pipeline Specification — Phase 3

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08

---

## 1. End-to-End Voice Flow

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ User     │    │ Browser  │    │ Backend  │    │ Whisper  │    │ Chat     │
│ speaks   │───►│ records  │───►│ receives │───►│ STT     │───►│ Service  │
│          │    │ audio    │    │ audio    │    │         │    │ (as text)│
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘
                  WebRTC         POST /api/       API or         Normal
                  MediaRecorder  media/transcribe Local          chat flow
```

---

## 2. Frontend Recording

### 2.1 MediaRecorder API

```typescript
class AudioRecorder {
  private mediaRecorder: MediaRecorder | null = null;
  private chunks: Blob[] = [];
  private stream: MediaStream | null = null;
  
  async start(): Promise<void> {
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        channelCount: 1,        // Mono for smaller files
        sampleRate: 16000,      // Whisper optimal rate
        echoCancellation: true,
        noiseSuppression: true,
      }
    });
    
    this.mediaRecorder = new MediaRecorder(this.stream, {
      mimeType: this.getSupportedMimeType(),
      audioBitsPerSecond: 64000,  // 64kbps for speech
    });
    
    this.chunks = [];
    this.mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) this.chunks.push(e.data);
    };
    
    this.mediaRecorder.start(1000); // Chunk every 1 second
  }
  
  stop(): Blob {
    this.mediaRecorder?.stop();
    this.stream?.getTracks().forEach(t => t.stop());
    return new Blob(this.chunks, { type: this.mediaRecorder!.mimeType });
  }
  
  private getSupportedMimeType(): string {
    const types = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4'];
    return types.find(t => MediaRecorder.isTypeSupported(t)) || 'audio/webm';
  }
}
```

### 2.2 Recording UI States

```
┌─────────────────────────────────────────┐
│ State: IDLE                              │
│ [🎤] ← Mic button (gray)                │
│                                          │
│ State: RECORDING                         │
│ [⏹️ 0:12] ← Red dot + timer + waveform  │
│ ════════════════════ ← Audio waveform    │
│                                          │
│ State: PROCESSING                        │
│ [⏳ Transcribing...] ← Spinner           │
│                                          │
│ State: DONE                              │
│ [🎤] + transcribed text in input area    │
└─────────────────────────────────────────┘
```

### 2.3 Waveform Visualization

```typescript
// Real-time audio level visualization using AnalyserNode
function createWaveformVisualizer(stream: MediaStream): AnalyserNode {
  const audioContext = new AudioContext();
  const source = audioContext.createMediaStreamSource(stream);
  const analyser = audioContext.createAnalyser();
  analyser.fftSize = 256;
  source.connect(analyser);
  
  // Read frequency data in animation loop
  const dataArray = new Uint8Array(analyser.frequencyBinCount);
  
  function draw() {
    analyser.getByteFrequencyData(dataArray);
    // Render bars to canvas
    requestAnimationFrame(draw);
  }
  draw();
  
  return analyser;
}
```

---

## 3. Backend Transcription

### 3.1 API Endpoint

```
POST /api/media/transcribe
Content-Type: multipart/form-data
```

**Request:**
```
audio: <binary file>
language: "ar"         (optional, auto-detect if omitted)
model: "whisper-1"     (optional)
```

**Response** `200 OK`:
```json
{
  "text": "مرحباً، أريد تلخيص هذا المستند",
  "language": "ar",
  "confidence": 0.94,
  "duration_seconds": 3.5,
  "model_used": "whisper-1",
  "processing_time_ms": 1200
}
```

### 3.2 Whisper Integration

```python
# Primary: OpenAI Whisper API
async def transcribe_api(audio_path: str, language: str = None) -> TranscriptionResult:
    client = openai.AsyncOpenAI()
    with open(audio_path, "rb") as f:
        response = await client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            language=language,
            response_format="verbose_json",
        )
    return TranscriptionResult(
        text=response.text,
        language=response.language,
        duration=response.duration,
        segments=response.segments,
    )

# Fallback: Local Whisper (if installed)
async def transcribe_local(audio_path: str, language: str = None) -> TranscriptionResult:
    import whisper
    model = whisper.load_model("base")  # or "small" for better quality
    result = model.transcribe(audio_path, language=language)
    return TranscriptionResult(
        text=result["text"],
        language=result["language"],
        segments=result["segments"],
    )
```

### 3.3 Audio Pre-processing

```python
async def preprocess_audio(file_path: str) -> str:
    """Normalize audio for optimal Whisper performance."""
    import subprocess
    
    output_path = file_path.replace(Path(file_path).suffix, ".wav")
    
    # Convert to 16kHz mono WAV using ffmpeg
    subprocess.run([
        "ffmpeg", "-i", file_path,
        "-ar", "16000",       # 16kHz sample rate
        "-ac", "1",           # Mono
        "-c:a", "pcm_s16le",  # 16-bit PCM
        output_path
    ], check=True, capture_output=True)
    
    return output_path
```

---

## 4. Voice-to-Chat Integration

After transcription, the text flows into the normal chat pipeline:

```python
@router.post("/api/chat")
async def chat(request: ChatRequest):
    # ChatRequest now supports:
    # - message: str (text)
    # - audio_transcript: Optional[str] (from voice)
    # - attachments: list[Attachment] (images/files)
    
    # Combine all inputs into the message
    full_message = request.message or ""
    if request.audio_transcript:
        full_message = request.audio_transcript + "\n" + full_message
    
    # Continue with normal chat flow...
```

---

## 5. Configuration

```bash
# .env additions
WHISPER_PROVIDER=api           # "api" or "local"
WHISPER_MODEL=whisper-1        # API model name
WHISPER_LOCAL_MODEL=base       # Local model size: tiny/base/small/medium
WHISPER_DEFAULT_LANGUAGE=       # Empty = auto-detect
MAX_AUDIO_DURATION_SECONDS=300  # 5 minutes
MAX_AUDIO_FILE_SIZE_MB=25
```
