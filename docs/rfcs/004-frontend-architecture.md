# RFC-004: Frontend Architecture & State Management

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 1

---

## Summary

This RFC defines the frontend architecture, component patterns, state management approach, and styling strategy for the React chat application.

---

## Motivation

The frontend must be:
1. **Responsive** — Works on desktop and tablet
2. **Real-time** — Smooth token-by-token streaming
3. **Accessible** — Full keyboard nav, screen reader support, RTL for Arabic
4. **Extensible** — Easy to add new pages/features in later phases
5. **Premium-feeling** — Not a generic chatbot UI

---

## Design

### Tech Stack Decision

| Tool | Choice | Rationale |
|---|---|---|
| Framework | React 18+ | Concurrent features, large ecosystem |
| Language | TypeScript (strict) | Type safety, better IDE experience |
| Build | Vite 5+ | Fast HMR, native ESM |
| Styling | Vanilla CSS with custom properties | Full control, no framework lock-in |
| HTTP | fetch API + custom wrapper | No extra dependency, native SSE support |
| Markdown | react-markdown + remark-gfm | Tables, code blocks, checkboxes |
| Code Highlight | react-syntax-highlighter | Syntax coloring in AI responses |
| Icons | Lucide React | Consistent, lightweight, tree-shakeable |

### Why NOT Tailwind CSS

| Concern | Our Choice |
|---|---|
| Design system control | CSS custom properties give us full theming |
| Bundle size | Vanilla CSS is smaller |
| Readability | Semantic class names > utility chains |
| Future phases | Easier to maintain custom design language |

### Component Architecture

```
App
├── MainLayout
│   ├── Header
│   │   ├── SidebarToggle
│   │   ├── AppTitle
│   │   ├── ModelSelector
│   │   └── ThemeToggle
│   ├── Sidebar
│   │   ├── NavLinks
│   │   ├── ConnectionStatus
│   │   └── ModelInfo
│   └── MainContent
│       └── ChatContainer
│           ├── WelcomeScreen (when empty)
│           ├── MessageList
│           │   └── MessageBubble (×N)
│           │       ├── Avatar
│           │       ├── MarkdownRenderer
│           │       └── MessageMeta
│           ├── TypingIndicator
│           └── ChatInput
│               ├── AttachButton (disabled P1)
│               ├── TextArea
│               ├── CharCounter
│               └── SendButton
└── ErrorBoundary
```

### State Management Strategy

**No Redux, no Zustand.** For Phase 1, React's built-in tools are sufficient:

```
Component state  → useState (UI-only state: sidebar open, theme)
Shared state     → useReducer + Context (chat messages, model selection)
Server state     → Custom hooks with fetch (models list, health)
Persisted state  → localStorage helper (theme, selected model)
```

#### Chat State (Core)

```typescript
// useChat.ts — The central chat hook

interface ChatState {
  messages: ChatMessage[];
  isStreaming: boolean;
  currentStreamId: string | null;
  error: ApiError | null;
  selectedModel: string;
}

function chatReducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case 'ADD_USER_MESSAGE':
      return {
        ...state,
        messages: [...state.messages, createUserMessage(action.payload)],
        error: null,
      };
    
    case 'START_STREAMING':
      return {
        ...state,
        isStreaming: true,
        currentStreamId: action.payload,
        messages: [...state.messages, createEmptyAssistantMessage(action.payload)],
      };
    
    case 'APPEND_TOKEN':
      return {
        ...state,
        messages: state.messages.map(m =>
          m.id === state.currentStreamId
            ? { ...m, content: m.content + action.payload }
            : m
        ),
      };
    
    case 'FINISH_STREAMING':
      return {
        ...state,
        isStreaming: false,
        currentStreamId: null,
      };
    
    case 'SET_ERROR':
      return { ...state, error: action.payload, isStreaming: false };
    
    case 'SET_MODEL':
      return { ...state, selectedModel: action.payload };
    
    case 'CLEAR_MESSAGES':
      return { ...state, messages: [] };
    
    default:
      return state;
  }
}
```

### Streaming Implementation

```typescript
// Core streaming logic inside useChat hook

async function sendMessage(content: string) {
  dispatch({ type: 'ADD_USER_MESSAGE', payload: content });
  
  const streamId = generateId();
  dispatch({ type: 'START_STREAMING', payload: streamId });

  try {
    const response = await fetch(`${API_URL}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: content,
        model: state.selectedModel,
        history: state.messages.slice(-50), // Last 50 messages
        options: { stream: true },
      }),
    });

    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const reader = response.body!.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const events = parseSSEBuffer(buffer);
      buffer = events.remaining;

      for (const event of events.parsed) {
        if (event.type === 'token') {
          dispatch({ type: 'APPEND_TOKEN', payload: event.data.content });
        } else if (event.type === 'error') {
          dispatch({ type: 'SET_ERROR', payload: event.data });
        }
      }
    }
    
    dispatch({ type: 'FINISH_STREAMING' });
  } catch (error) {
    dispatch({ type: 'SET_ERROR', payload: { code: 'NETWORK', message: String(error) } });
  }
}
```

---

## Styling Architecture

### File Organization
```
styles/
├── globals.css          # Reset, CSS variables, base styles
├── layout.css           # Grid, sidebar, header
├── chat.css             # Chat-specific styles
├── components.css       # Shared component styles (buttons, dropdowns)
└── animations.css       # All keyframe animations
```

### BEM-Inspired Naming
```css
/* Block */
.chat-input { }

/* Element */
.chat-input__textarea { }
.chat-input__send-button { }

/* Modifier */
.chat-input__send-button--disabled { }
.message-bubble--user { }
.message-bubble--assistant { }
```

---

## RTL & Arabic Support

```css
/* Auto-detect direction based on content */
.message-bubble__content {
  direction: auto;
  unicode-bidi: plaintext;
  text-align: start;
}

/* RTL-aware spacing */
.sidebar {
  inset-inline-start: 0;  /* Left in LTR, Right in RTL */
}
```

---

## Performance Considerations

1. **Virtualized message list** — Not needed in Phase 1 (< 100 messages), add in Phase 2
2. **Memoized components** — `React.memo` on `MessageBubble` to prevent re-renders during streaming
3. **Debounced input** — Character counter updates debounced at 100ms
4. **Lazy code highlighting** — `react-syntax-highlighter` loaded only when code blocks are present

---

## Decision

Use **React + Vite + TypeScript + Vanilla CSS** with `useReducer` for state management. No external state libraries. The architecture is intentionally lean to avoid premature complexity while remaining extensible through clear component boundaries and hook-based logic.
