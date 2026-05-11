# RFC-001: Project Structure & Module Organization

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 1

---

## Summary

This RFC defines the directory structure, module organization, and development conventions for the Personal AI Companion project. The goal is to establish a clean, scalable foundation that supports incremental growth through Phase 2–6 without requiring structural rewrites.

---

## Motivation

The project will grow from a simple chat interface (Phase 1) to a complex multi-agent system with skills, governance, and automation (Phase 6). Choosing the wrong structure now would force painful refactoring later. We need a structure that is:

1. **Simple for Phase 1** — No over-engineering
2. **Extensible for Phase 6** — Clear plugin points
3. **Cross-platform** — No OS-specific paths in structure
4. **Monorepo** — Single repository for backend + frontend

---

## Design

### Top-Level Structure

```
personal-ai-assistant/
├── backend/                  # Python FastAPI application
├── frontend/                 # React + Vite application
├── docs/                     # All project documentation
│   ├── specs/               # Technical specifications
│   └── rfcs/                # Request for Comments
├── data/                     # Runtime data (gitignored)
│   ├── db/                  # SQLite databases
│   ├── logs/                # Log files
│   └── uploads/             # User-uploaded files
├── scripts/                  # Utility scripts
│   ├── setup.py             # First-time setup
│   └── health_check.py      # System health verification
├── tests/                    # Integration tests
├── .env.example              # Environment template
├── .gitignore
├── docker-compose.yml
├── docker-compose.dev.yml    # Development overrides
├── Makefile                  # Common commands
└── README.md
```

### Backend Module Pattern

Each backend module follows this pattern:

```
module/
├── __init__.py              # Public interface (re-exports)
├── service.py               # Business logic
├── models.py                # Pydantic schemas
├── repository.py            # Data access (if needed)
└── exceptions.py            # Module-specific errors
```

This is called the **"Service Module"** pattern. Every module exposes its public API through `__init__.py` and hides internal implementation details.

### Dependency Direction

```
api/ → core/ → providers/
 │       │         │
 └───────┼─────────┘
         ▼
      models/ (shared data types)
```

- `api/` depends on `core/` (never the reverse)
- `core/` depends on `providers/` through interfaces
- `models/` is shared by all layers (no business logic)
- `utils/` has zero internal dependencies

### Import Rules

```python
# ✅ Correct: route imports service
from backend.core.chat_service import ChatService

# ✅ Correct: service imports model
from backend.models.chat import ChatRequest

# ❌ Wrong: service imports route
from backend.api.routes.chat import router

# ❌ Wrong: provider imports service
from backend.core.chat_service import ChatService
```

---

## Conventions

### Naming
- **Files:** `snake_case.py`, `PascalCase.tsx`
- **Classes:** `PascalCase`
- **Functions:** `snake_case` (Python), `camelCase` (TypeScript)
- **Constants:** `UPPER_SNAKE_CASE`
- **API routes:** `kebab-case` (e.g., `/api/chat`)

### Python Standards
- Python 3.11+ with type hints everywhere
- `pyproject.toml` for project metadata
- `ruff` for linting and formatting
- `pytest` for testing

### TypeScript Standards
- Strict mode enabled
- ESLint + Prettier for formatting
- Barrel exports (`index.ts`) per feature folder
- No `any` type — use `unknown` if needed

---

## Alternatives Considered

| Alternative | Why Rejected |
|---|---|
| Microservices | Over-engineered for local-first single-user app |
| Monolithic single folder | Won't scale past Phase 2 |
| Separate repos (FE/BE) | Adds friction for solo/small team development |
| Django instead of FastAPI | Synchronous by default, heavier for streaming |

---

## Decision

Adopt the **monorepo layered monolith** structure as described. Review at the end of Phase 3 if any structural changes are needed.
