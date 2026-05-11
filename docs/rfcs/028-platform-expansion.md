# RFC-028: Platform Expansion — Desktop, Mobile & Telegram

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 6

---

## Summary

This RFC defines the strategy for expanding the companion beyond the browser: a standalone desktop application (Tauri), a Progressive Web App for mobile, a Telegram bot bridge, and basic multi-device synchronization.

---

## Motivation

The companion currently requires a browser tab. This limits usability:
1. **Desktop app** — Runs from system tray, always available, no browser needed
2. **PWA** — Use on phone without building a native app
3. **Telegram** — Access the companion from any device with Telegram
4. **Sync** — Same conversations and memory across all devices

---

## Design

### Why Tauri (Not Electron)

| Criteria | Electron | Tauri |
|---|---|---|
| Binary size | ~150 MB | ~10 MB |
| RAM usage | ~200–500 MB | ~50–100 MB |
| Backend integration | Node.js | Rust (can spawn Python sidecar) |
| Cross-platform | ✅ | ✅ |
| Maturity | Very mature | Mature (v2) |
| WebView | Bundled Chromium | System WebView |
| **Verdict** | Fallback option | **Primary choice** ✅ |

### Desktop App Architecture

```
┌─────────────────────────────────────────────┐
│              Tauri Application               │
│                                             │
│  ┌───────────────────────────────────────┐  │
│  │        Tauri Rust Core                │  │
│  │                                       │  │
│  │  • Window management                 │  │
│  │  • System tray icon + menu           │  │
│  │  • Auto-start on OS boot             │  │
│  │  • Native OS notifications           │  │
│  │  • File dialog integration           │  │
│  │  • Global hotkey (Alt+Space)         │  │
│  │  • Sidecar process management        │  │
│  └───────────────┬───────────────────────┘  │
│                  │                           │
│  ┌───────────────▼───────────────────────┐  │
│  │     Python Backend (Sidecar)          │  │
│  │     FastAPI on localhost:8000         │  │
│  │     Started/stopped by Tauri          │  │
│  └───────────────────────────────────────┘  │
│                                             │
│  ┌───────────────────────────────────────┐  │
│  │        WebView (Frontend)             │  │
│  │        React app loaded from          │  │
│  │        bundled static files           │  │
│  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

### Tauri Sidecar Management

```rust
// src-tauri/src/main.rs
use tauri::api::process::Command;

fn main() {
    tauri::Builder::default()
        .setup(|app| {
            // Start Python backend as sidecar
            let (mut rx, child) = Command::new_sidecar("python-backend")
                .expect("failed to create sidecar")
                .spawn()
                .expect("failed to spawn sidecar");
            
            // Monitor sidecar output
            tauri::async_runtime::spawn(async move {
                while let Some(event) = rx.recv().await {
                    match event {
                        CommandEvent::Stdout(line) => println!("Backend: {}", line),
                        CommandEvent::Stderr(line) => eprintln!("Backend error: {}", line),
                        _ => {}
                    }
                }
            });
            
            Ok(())
        })
        .system_tray(create_system_tray())
        .on_system_tray_event(handle_tray_event)
        .run(tauri::generate_context!())
        .expect("error while running application");
}
```

### System Tray Menu

```
┌─────────────────────────┐
│ 🤖 AI Companion         │
│ ─────────────────────── │
│ 📝 Open Chat            │
│ 📋 Today's Summary      │
│ 🔔 Notifications (3)    │
│ ─────────────────────── │
│ ⚙️ Settings             │
│ 🔄 Sync Now             │
│ ─────────────────────── │
│ ❌ Quit                  │
└─────────────────────────┘
```

### PWA Strategy

The existing React frontend becomes a PWA with:

```javascript
// service-worker.js
const CACHE_NAME = 'ai-companion-v1';
const STATIC_ASSETS = [
  '/', '/index.html', '/assets/main.js', '/assets/main.css',
  '/icons/192.png', '/icons/512.png',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(STATIC_ASSETS))
  );
});

self.addEventListener('fetch', (event) => {
  // Cache-first for static assets, network-first for API
  if (event.request.url.includes('/api/')) {
    event.respondWith(networkFirst(event.request));
  } else {
    event.respondWith(cacheFirst(event.request));
  }
});
```

### Telegram Bot Integration

```
Telegram User → Telegram Bot API → TelegramBridge → Companion API
                                        │
                                        ├── Map Telegram user to local user
                                        ├── Forward messages to /api/chat
                                        ├── Return responses to Telegram
                                        └── Handle media (photos, voice)
```

**User Linking Flow:**
```
1. User starts bot: /start
2. Bot sends link: "Click to link your account: http://localhost:8000/link?code=ABC123"
3. User opens link in browser (same device or LAN)
4. Logs in with local credentials
5. Bot now maps Telegram ID → local user ID
6. All Telegram messages go to that user's companion
```

### Multi-Device Sync

**Strategy: Change Data Capture (CDC) with SQLite**

```
Device A makes changes → Write to sync_changelog → 
    Sync endpoint exposes changes since last sync →
    Device B polls for changes → Applies them locally
```

**Conflict Resolution: Last-Write-Wins (LWW)**

```python
class SyncEngine:
    async def apply_remote_change(self, change: ChangeRecord):
        local = await self.db.get(change.table, change.record_id)
        
        if not local:
            # New record — insert
            await self.db.insert(change.table, change.data)
        elif change.timestamp > local.updated_at:
            # Remote is newer — update
            await self.db.update(change.table, change.data)
        else:
            # Local is newer — skip (log conflict)
            await self.conflict_log.append(change)
```

**What Syncs:**

| Data | Synced? | Strategy |
|---|---|---|
| Messages | ✅ | Full sync |
| User facts/memories | ✅ | Full sync |
| Tasks & events | ✅ | Full sync |
| Notifications | ✅ | Full sync |
| User settings | ✅ | LWW |
| Automation rules | ✅ | LWW |
| Audit logs | ❌ | Device-local only |
| Session tokens | ❌ | Device-specific |
| File uploads | ❌ | Too large; metadata only |
| ChromaDB vectors | ❌ | Rebuilt locally from synced data |

---

## Decision

Use **Tauri** (Rust) for the desktop app with the Python backend as a sidecar process. System tray for always-available access with global hotkey (Alt+Space). Convert existing frontend to a **PWA** with service worker for mobile use. Build a **Telegram bot bridge** that maps Telegram users to local accounts. Implement **SQLite-based change tracking** for multi-device sync with last-write-wins conflict resolution. Sync messages, memories, tasks, and settings; exclude audit logs, sessions, and large files.
