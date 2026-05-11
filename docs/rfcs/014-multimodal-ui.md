# RFC-014: Multimodal Chat UI

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 3

---

## Summary

This RFC defines the frontend changes needed to support voice recording, image/file uploads, attachment previews, and drag-and-drop — transforming the text-only chat into a full multimodal experience.

---

## Motivation

The chat input area needs to evolve from a simple text box to a rich media input that handles:
1. Voice recording with visual feedback (waveform, timer)
2. Image upload from file picker, clipboard paste, and drag-and-drop
3. Document upload with file type icons and preview
4. Multiple attachments per message
5. Upload progress indicators
6. Attachment removal before sending

All while maintaining the clean, premium aesthetic established in Phase 1.

---

## Design

### Updated Chat Input Area

```
┌─────────────────────────────────────────────────────────────┐
│ Attachments Preview Bar (visible when attachments exist)     │
│ ┌──────────┐ ┌──────────┐ ┌──────────┐                     │
│ │ 📸 IMG   │ │ 📄 PDF   │ │ 🎤 Voice │                     │
│ │ photo.jpg│ │report.pdf│ │  0:12    │                     │
│ │  [✕]    │ │  [✕]    │ │  [✕]    │                     │
│ └──────────┘ └──────────┘ └──────────┘                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  [📎]  [Message input area...              ] [🎤] [➤ Send] │
│                                                             │
│  Drag files here or paste from clipboard                    │
└─────────────────────────────────────────────────────────────┘

Recording State:
┌─────────────────────────────────────────────────────────────┐
│  [⏹ Stop]  ●REC 0:12  ═══════════╪════════  [🗑 Cancel]   │
│            red dot      waveform visualization              │
└─────────────────────────────────────────────────────────────┘
```

### Attachment Preview Cards

```css
/* Image Preview */
.attachment-card--image {
  width: 80px;
  height: 80px;
  border-radius: var(--radius-md);
  background-size: cover;
  position: relative;
}

/* Document Preview */
.attachment-card--document {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2) var(--space-3);
  background: var(--bg-input);
  border-radius: var(--radius-md);
}

/* Audio Preview */
.attachment-card--audio {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2) var(--space-3);
}

/* Remove button */
.attachment-card__remove {
  position: absolute;
  top: -6px;
  right: -6px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--color-error);
  color: white;
  cursor: pointer;
}

/* Upload progress */
.attachment-card__progress {
  position: absolute;
  bottom: 0;
  left: 0;
  height: 3px;
  background: var(--color-primary-500);
  transition: width 200ms ease;
}
```

### Message Bubble with Attachments

```
┌─────────────────────────────────────────┐
│ 👤 User                                 │
│                                         │
│ ┌─────────────────┐ ┌────────────────┐  │
│ │  📸              │ │ 📄 report.pdf  │  │
│ │  [image preview] │ │ 15 pages · 2MB │  │
│ │  800×600         │ │                │  │
│ └─────────────────┘ └────────────────┘  │
│                                         │
│ "لخص لي هذا التقرير مع تحليل الصورة"   │
│                                   23:30 │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│ 🤖 Assistant                            │
│                                         │
│ بناءً على الصورة والتقرير المرفقين:     │
│                                         │
│ **ملخص التقرير:**                       │
│ يتناول التقرير ثلاثة محاور رئيسية...   │
│                                         │
│ **تحليل الصورة:**                       │
│ تُظهر الصورة رسماً بيانياً يوضح...     │
│                                   23:32 │
└─────────────────────────────────────────┘
```

### Drag & Drop Zone

```typescript
function ChatDropZone({ onFilesDropped }: DropZoneProps) {
  const [isDragOver, setIsDragOver] = useState(false);

  return (
    <div
      className={`chat-dropzone ${isDragOver ? 'chat-dropzone--active' : ''}`}
      onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
      onDragLeave={() => setIsDragOver(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragOver(false);
        const files = Array.from(e.dataTransfer.files);
        onFilesDropped(files);
      }}
    >
      {isDragOver && (
        <div className="chat-dropzone__overlay">
          <div className="chat-dropzone__icon">📎</div>
          <div className="chat-dropzone__text">أفلت الملفات هنا</div>
        </div>
      )}
      {children}
    </div>
  );
}
```

```css
.chat-dropzone--active {
  position: relative;
}

.chat-dropzone__overlay {
  position: absolute;
  inset: 0;
  background: rgba(99, 102, 241, 0.15);
  border: 2px dashed var(--color-primary-400);
  border-radius: var(--radius-lg);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  z-index: 10;
  backdrop-filter: blur(4px);
  animation: fadeIn 150ms ease;
}

.chat-dropzone__icon {
  font-size: 3rem;
  animation: bounce 600ms ease infinite;
}
```

---

## New Frontend Components

```
frontend/src/components/
├── media/
│   ├── VoiceRecorder.tsx          # Mic button + recording UI
│   ├── WaveformVisualizer.tsx     # Real-time audio waveform
│   ├── AttachmentBar.tsx          # Preview bar above input
│   ├── AttachmentCard.tsx         # Single attachment preview
│   ├── ImagePreview.tsx           # Image thumbnail with lightbox
│   ├── DocumentPreview.tsx        # File icon + name + size
│   ├── AudioPreview.tsx           # Audio playback mini-player
│   ├── UploadProgress.tsx         # Progress bar component
│   ├── DropZone.tsx               # Drag & drop wrapper
│   └── FileTypeIcon.tsx           # Icons per file type
├── chat/
│   ├── ChatInput.tsx              # MODIFIED: add mic + attach buttons
│   └── MessageBubble.tsx          # MODIFIED: render attachments
```

### New Hooks

```typescript
// useVoiceRecorder.ts
interface UseVoiceRecorder {
  isRecording: boolean;
  duration: number;          // seconds
  audioLevel: number;        // 0-1 for waveform
  startRecording: () => Promise<void>;
  stopRecording: () => Promise<Blob>;
  cancelRecording: () => void;
  error: string | null;
}

// useFileUpload.ts
interface UseFileUpload {
  uploadFile: (file: File) => Promise<UploadResult>;
  uploadProgress: Record<string, number>;  // fileId → 0-100
  cancelUpload: (fileId: string) => void;
}

// useAttachments.ts
interface UseAttachments {
  attachments: Attachment[];
  addAttachment: (file: File) => void;
  removeAttachment: (id: string) => void;
  clearAttachments: () => void;
  totalSize: number;
  isUploading: boolean;
}
```

---

## File Upload Implementation

```typescript
async function uploadFile(file: File, onProgress: (pct: number) => void): Promise<UploadResult> {
  // Validate before upload
  validateFile(file);
  
  const formData = new FormData();
  formData.append('file', file);
  
  const xhr = new XMLHttpRequest();
  
  return new Promise((resolve, reject) => {
    xhr.upload.addEventListener('progress', (e) => {
      if (e.lengthComputable) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    });
    
    xhr.addEventListener('load', () => {
      if (xhr.status === 200) {
        resolve(JSON.parse(xhr.responseText));
      } else {
        reject(new Error(`Upload failed: ${xhr.status}`));
      }
    });
    
    xhr.addEventListener('error', () => reject(new Error('Network error')));
    
    xhr.open('POST', `${API_URL}/api/media/upload`);
    xhr.send(formData);
  });
}

function validateFile(file: File): void {
  const MAX_SIZE = 50 * 1024 * 1024; // 50MB
  const ALLOWED_TYPES = new Set([
    'image/jpeg', 'image/png', 'image/gif', 'image/webp',
    'audio/webm', 'audio/mp3', 'audio/wav', 'audio/ogg',
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain', 'text/markdown', 'text/csv', 'application/json',
  ]);
  
  if (file.size > MAX_SIZE) {
    throw new Error(`File too large (max ${MAX_SIZE / 1024 / 1024}MB)`);
  }
  
  if (!ALLOWED_TYPES.has(file.type) && !file.name.match(/\.(txt|md|log|yaml|yml)$/i)) {
    throw new Error(`File type '${file.type || file.name.split('.').pop()}' is not supported`);
  }
}
```

---

## Accessibility

| Feature | Implementation |
|---|---|
| Voice recording | `aria-label="Start recording"`, keyboard shortcut (Ctrl+Shift+M) |
| File attachment | `aria-label="Attach file"`, standard file picker dialog |
| Upload progress | `aria-live="polite"` + `role="progressbar"` |
| Image preview | Alt text from Vision API description |
| Drag & drop | `aria-dropeffect="copy"`, keyboard fallback via file button |
| Remove attachment | `aria-label="Remove {filename}"`, focus management |

---

## Decision

Extend the chat input with **three input modes** (text, voice, file) coexisting simultaneously. Use native browser APIs (MediaRecorder, Clipboard, Drag & Drop) — no third-party upload libraries. Show attachment previews above the input area with remove buttons. Render attachments inline within message bubbles. Keep the premium dark-mode aesthetic with smooth animations.
