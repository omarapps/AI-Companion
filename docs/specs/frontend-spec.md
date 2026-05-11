# Frontend Specification — Phase 1

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08

---

## 1. Design System

### 1.1 Color Palette

```css
:root {
  /* Primary — Deep Blue/Indigo gradient feel */
  --color-primary-50: #eef2ff;
  --color-primary-100: #e0e7ff;
  --color-primary-200: #c7d2fe;
  --color-primary-400: #818cf8;
  --color-primary-500: #6366f1;
  --color-primary-600: #4f46e5;
  --color-primary-700: #4338ca;
  --color-primary-900: #312e81;

  /* Neutral — Slate grays */
  --color-neutral-50: #f8fafc;
  --color-neutral-100: #f1f5f9;
  --color-neutral-200: #e2e8f0;
  --color-neutral-300: #cbd5e1;
  --color-neutral-400: #94a3b8;
  --color-neutral-500: #64748b;
  --color-neutral-600: #475569;
  --color-neutral-700: #334155;
  --color-neutral-800: #1e293b;
  --color-neutral-900: #0f172a;
  --color-neutral-950: #020617;

  /* Accent */
  --color-accent: #06b6d4;          /* Cyan for interactive elements */
  --color-success: #10b981;
  --color-warning: #f59e0b;
  --color-error: #ef4444;
}

/* Dark Mode (default) */
[data-theme="dark"] {
  --bg-primary: var(--color-neutral-950);
  --bg-secondary: var(--color-neutral-900);
  --bg-chat: var(--color-neutral-800);
  --bg-input: var(--color-neutral-700);
  --text-primary: var(--color-neutral-50);
  --text-secondary: var(--color-neutral-400);
  --border-color: var(--color-neutral-700);
  --user-bubble: var(--color-primary-600);
  --assistant-bubble: var(--color-neutral-800);
}

/* Light Mode */
[data-theme="light"] {
  --bg-primary: #ffffff;
  --bg-secondary: var(--color-neutral-50);
  --bg-chat: #ffffff;
  --bg-input: var(--color-neutral-100);
  --text-primary: var(--color-neutral-900);
  --text-secondary: var(--color-neutral-500);
  --border-color: var(--color-neutral-200);
  --user-bubble: var(--color-primary-500);
  --assistant-bubble: var(--color-neutral-100);
}
```

### 1.2 Typography

```css
/* Google Font: Inter for UI, JetBrains Mono for code */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --font-sans: 'Inter', -apple-system, system-ui, sans-serif;
  --font-mono: 'JetBrains Mono', 'Fira Code', monospace;
  --font-size-xs: 0.75rem;
  --font-size-sm: 0.875rem;
  --font-size-base: 1rem;
  --font-size-lg: 1.125rem;
  --font-size-xl: 1.25rem;
  --font-size-2xl: 1.5rem;
}
```

### 1.3 Spacing & Sizing

```css
:root {
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-12: 3rem;
  --radius-sm: 0.375rem;
  --radius-md: 0.5rem;
  --radius-lg: 0.75rem;
  --radius-xl: 1rem;
  --radius-full: 9999px;
  --sidebar-width: 280px;
  --header-height: 64px;
  --input-height: 56px;
  --max-chat-width: 800px;
}
```

### 1.4 Animations

```css
:root {
  --transition-fast: 150ms ease;
  --transition-base: 200ms ease;
  --transition-slow: 300ms ease;
}

/* Smooth message entrance */
@keyframes messageSlideIn {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Typing indicator pulse */
@keyframes typingPulse {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
  40% { transform: scale(1); opacity: 1; }
}

/* Glassmorphism for overlays */
.glass {
  background: rgba(15, 23, 42, 0.7);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.08);
}
```

---

## 2. Page Layout

```
┌──────────────────────────────────────────────────┐
│ Header (64px)                                    │
│ [☰ Toggle] [AI Companion]        [Model ▼] [🌙] │
├────────────┬─────────────────────────────────────┤
│ Sidebar    │ Chat Area                           │
│ (280px)    │                                     │
│            │  ┌─────────────────────────────┐    │
│ [🏠 Home]  │  │ Message Bubble (user)       │    │
│ [⚙ Settings│  │ ┌─────────────────────────┐ │    │
│            │  │ │ Message Bubble (AI)     │ │    │
│ ──────     │  │ │ with markdown rendering │ │    │
│ Model Info │  │ └─────────────────────────┘ │    │
│ Status     │  │                             │    │
│            │  │ TypingIndicator (● ● ●)     │    │
│            │  └─────────────────────────────┘    │
│            │                                     │
│            │ ┌───────────────────────────────┐   │
│            │ │ [📎] [Message input...] [Send]│   │
│            │ └───────────────────────────────┘   │
├────────────┴─────────────────────────────────────┤
│ Status Bar: Connected ● | Model: GPT-4o | Tokens│
└──────────────────────────────────────────────────┘
```

---

## 3. Component Specifications

### 3.1 ChatContainer
- Full-height container occupying main content area
- Auto-scrolls to bottom on new messages
- Shows welcome screen when no messages exist
- Responsive: sidebar collapses on screens < 768px

### 3.2 MessageBubble
- **User messages:** Right-aligned, primary color background, white text
- **AI messages:** Left-aligned, neutral background, with avatar icon
- Supports full Markdown rendering (headings, lists, code blocks, tables)
- Code blocks with syntax highlighting and copy button
- RTL support for Arabic text (auto-detected via `dir="auto"`)
- Smooth fade-in animation on appearance
- Timestamp shown on hover

### 3.3 ChatInput
- Multi-line textarea that expands up to 6 lines
- Send button (enabled only when input is non-empty)
- `Enter` to send, `Shift+Enter` for new line
- Attachment button (disabled in Phase 1, placeholder for Phase 3)
- Character counter near limit (> 30,000 chars)

### 3.4 TypingIndicator
- Three animated dots with staggered pulse animation
- Shows "AI is thinking..." text
- Displays model name being used
- Auto-hides when response starts streaming

### 3.5 ModelSelector (Header Dropdown)
- Lists all available models from `/api/models`
- Groups by provider (OpenAI, Anthropic, etc.)
- Shows capabilities badges (text, vision, code)
- Indicates default model with star icon
- Persists selection to localStorage

### 3.6 Sidebar
- Collapsible (hamburger menu toggle)
- Connection status indicator (green/red dot)
- Current model info display
- Settings link (placeholder for Phase 2+)
- Smooth slide animation on toggle

---

## 4. State Management

```typescript
// Chat State (useChat hook)
interface ChatState {
  messages: ChatMessage[];
  isLoading: boolean;
  isStreaming: boolean;
  currentStreamContent: string;
  error: string | null;
  selectedModel: string | null;
}

// Actions
type ChatAction =
  | { type: 'SEND_MESSAGE'; payload: string }
  | { type: 'STREAM_TOKEN'; payload: string }
  | { type: 'STREAM_COMPLETE'; payload: ChatMessage }
  | { type: 'SET_ERROR'; payload: string }
  | { type: 'CLEAR_ERROR' }
  | { type: 'SET_MODEL'; payload: string }
  | { type: 'CLEAR_HISTORY' };
```

---

## 5. Responsive Breakpoints

| Breakpoint | Layout Change |
|---|---|
| ≥ 1024px | Full layout: sidebar + chat |
| 768–1023px | Sidebar overlay (toggleable) |
| < 768px | Sidebar hidden, full-width chat, compact header |

---

## 6. Accessibility Requirements

- Keyboard navigation for all interactive elements
- `aria-live` region for streaming messages
- Focus management when new messages appear
- High contrast ratio (WCAG AA minimum)
- Screen reader support for message roles
- `dir="auto"` on all text content for RTL languages
