# RFC-009: Memory UI & User Control

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 2

---

## Summary

This RFC defines the frontend "My Memory" page where users can view, edit, and delete everything the system has learned about them — providing full transparency and control over their personal data.

---

## Motivation

Trust is essential for a personal companion. Users must:
1. **See** exactly what the system knows about them
2. **Understand** where each piece of information came from
3. **Correct** wrong or outdated information
4. **Delete** anything they don't want stored
5. **Feel confident** the system isn't secretly storing things

---

## Design

### Page Layout

```
┌──────────────────────────────────────────────────┐
│ Header: [← Back to Chat]  My Memory  [Export 📥]│
├──────────────────────────────────────────────────┤
│                                                   │
│  ┌──────────────────────────────────────────────┐ │
│  │ 📊 Memory Stats                              │ │
│  │ 28 facts · 5 open tasks · 3 upcoming events  │ │
│  │ 342 messages stored · 156 memories indexed    │ │
│  └──────────────────────────────────────────────┘ │
│                                                   │
│  ┌─────────────────────────────────────────┐      │
│  │ [🧠 Facts] [📋 Tasks] [📅 Events] [⚙️ Prefs]│ │
│  └─────────────────────────────────────────┘      │
│                                                   │
│  ═══════════════════════════════════════════      │
│  Tab: Facts                                       │
│  ═══════════════════════════════════════════      │
│                                                   │
│  Filter: [All Categories ▼] [Search... 🔍]       │
│                                                   │
│  ┌──────────────────────────────────────────────┐ │
│  │ 👤 Personal                                   │ │
│  │ ├── name: أحمد              [✏️] [🗑️]  95% │ │
│  │ ├── age: 32                 [✏️] [🗑️]  90% │ │
│  │ └── location: القاهرة       [✏️] [🗑️]  85% │ │
│  │                                               │ │
│  │ 💼 Work                                       │ │
│  │ ├── company: شركة X         [✏️] [🗑️]  80% │ │
│  │ └── role: مطور أول          [✏️] [🗑️]  75% │ │
│  │                                               │ │
│  │ 💻 Technical                                  │ │
│  │ ├── os: Windows 11          [✏️] [🗑️]  90% │ │
│  │ └── languages: Python, TS   [✏️] [🗑️]  85% │ │
│  │                                               │ │
│  │ Source: محادثة يوم 1 مايو 2026  [View 👁️]    │ │
│  └──────────────────────────────────────────────┘ │
│                                                   │
│  [+ Add Fact Manually]                            │
│                                                   │
│  ┌──────────────────────────────────────────────┐ │
│  │ ⚠️ Pending Review (2 items)                   │ │
│  │ ├── hobby: "كرة القدم" — Confidence: 55%     │ │
│  │ │   [✅ Confirm] [❌ Reject] [✏️ Edit]        │ │
│  │ └── car: "BMW" — Confidence: 50%              │ │
│  │     [✅ Confirm] [❌ Reject] [✏️ Edit]        │ │
│  └──────────────────────────────────────────────┘ │
│                                                   │
│  ┌──────────────────────────────────────────────┐ │
│  │ 🔴 Danger Zone                                │ │
│  │ [Delete All Memory]  [Export & Delete]         │ │
│  └──────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────┘
```

### Tab Views

#### Facts Tab
- Grouped by category (personal, work, technical, etc.)
- Each fact shows: key, value, confidence %, edit/delete buttons
- Source link shows which conversation produced the fact
- "Pending Review" section for low-confidence facts
- "Add Fact" button for manual entry

#### Tasks Tab
- Kanban-style columns: Open → In Progress → Done
- Each task shows: title, priority badge, due date, source link
- Drag to change status (or click to update)
- "Add Task" button
- Filter by priority and due date

#### Events Tab
- Calendar-style list view (today, this week, this month)
- Each event shows: title, date/time, location, source link
- "Add Event" button
- Past events in collapsed "History" section

#### Preferences Tab
- Simple key-value list grouped by domain
- Edit inline
- Reset to default option

---

## Frontend Components

### New Components

```
frontend/src/
├── components/
│   └── memory/
│       ├── MemoryPage.tsx           # Main memory page
│       ├── MemoryStats.tsx          # Stats bar
│       ├── FactsList.tsx            # Facts tab content
│       ├── FactCard.tsx             # Single fact display
│       ├── FactEditor.tsx           # Edit/create fact modal
│       ├── TaskBoard.tsx            # Tasks tab content
│       ├── TaskCard.tsx             # Single task display
│       ├── EventsList.tsx           # Events tab content
│       ├── EventCard.tsx            # Single event display
│       ├── PendingReview.tsx        # Low-confidence items
│       ├── MemorySearch.tsx         # Semantic search bar
│       └── DangerZone.tsx           # Delete all / export
├── hooks/
│   ├── useMemory.ts                # Memory CRUD operations
│   ├── useFacts.ts                 # Facts-specific hook
│   ├── useTasks.ts                 # Tasks-specific hook
│   └── useEvents.ts               # Events-specific hook
├── styles/
│   └── memory.css                  # Memory page styles
└── types/
    └── memory.ts                   # Memory TypeScript types
```

### New TypeScript Types

```typescript
interface UserFact {
  id: string;
  category: string;
  key: string;
  value: string;
  confidence: number;
  source_summary?: string;
  source_message_id?: string;
  learned_at: string;
  updated_at: string;
  expires_at?: string;
}

interface Task {
  id: string;
  title: string;
  description?: string;
  status: 'open' | 'in_progress' | 'done' | 'cancelled' | 'deferred';
  priority: 'low' | 'medium' | 'high' | 'urgent';
  due_date?: string;
  tags?: string[];
  source_summary?: string;
  created_at: string;
  completed_at?: string;
}

interface CalendarEvent {
  id: string;
  title: string;
  description?: string;
  start_time: string;
  end_time?: string;
  location?: string;
  source_summary?: string;
  created_at: string;
}

interface MemoryStats {
  total_messages: number;
  total_facts: number;
  total_tasks: { open: number; done: number; total: number };
  total_events: { upcoming: number; past: number; total: number };
  total_preferences: number;
  vector_store: { total_embeddings: number; storage_size_mb: number };
  database_size_mb: number;
}

interface MemorySearchResult {
  type: 'message' | 'fact' | 'task' | 'event';
  content: string;
  relevance_score: number;
  source: {
    conversation_id?: string;
    message_id?: string;
    fact_id?: string;
    date: string;
  };
}
```

---

## Design Aesthetic

The Memory page follows the same design system as the chat UI:

- **Dark mode first** with the same color palette
- **Cards** with subtle glass morphism effect for each fact/task/event
- **Confidence** shown as a colored progress bar (green > yellow > red)
- **Category icons** using Lucide icons
- **Smooth animations** for add/edit/delete operations
- **Confirmation modals** for destructive actions
- **Toast notifications** for success/error feedback
- **RTL support** for Arabic content

---

## Routing

```typescript
// App.tsx routing additions
<Route path="/" element={<ChatPage />} />
<Route path="/memory" element={<MemoryPage />} />
<Route path="/memory/search" element={<MemorySearchPage />} />
```

Navigation: Sidebar gets a "🧠 My Memory" link.

---

## Decision

Build a dedicated **Memory Page** accessible from the sidebar with tabbed views for facts, tasks, events, and preferences. Include source attribution for every item, a pending review section for low-confidence extractions, and full CRUD capability. Follow the existing design system for visual consistency.
