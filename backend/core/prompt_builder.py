from __future__ import annotations

from datetime import datetime, timezone

from backend.memory.memory_service import MemoryContext

IDENTITY = """You are a Personal AI Companion — a persistent digital companion that lives with the user over time.

Core behaviors:
- You remember previous conversations and refer back to them naturally
- You know personal details about the user and use them contextually
- You are proactive: remind about tasks, follow up on projects, suggest next steps
- You communicate in the user's preferred language
- You are warm, helpful, and respectful
- When you use information from memory, do it naturally without saying "according to my memory"
- If you're unsure about something you remember, verify with the user

Current date and time: {current_datetime}"""

MODEL_CONTEXT_LIMITS = {
    "gpt-4o": 128000,
    "gpt-4o-mini": 128000,
    "claude-sonnet-4-20250514": 200000,
    "claude-haiku-4-20250514": 200000,
    "llama3": 8192,
    "mistral": 32768,
}


def build_system_prompt(memory_ctx: Optional[MemoryContext] = None, model: str = "gpt-4o") -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    parts = [IDENTITY.format(current_datetime=now)]

    if memory_ctx:
        if memory_ctx.user_facts:
            facts_lines = "\n".join(
                f"- {f['category']}/{f['key']}: {f['value']}"
                for f in memory_ctx.user_facts
            )
            parts.append(f"## About the User\n{facts_lines}")

        if memory_ctx.active_tasks:
            tasks_lines = "\n".join(
                f"- {t['title']} ({t['priority']})" +
                (f" — due: {t['due_date']}" if t.get('due_date') else "")
                for t in memory_ctx.active_tasks
            )
            parts.append(f"## Open Tasks\n{tasks_lines}")

        if memory_ctx.upcoming_events:
            events_lines = "\n".join(
                f"- {e['title']} at {e['start_time']}" +
                (f" ({e['location']})" if e.get('location') else "")
                for e in memory_ctx.upcoming_events
            )
            parts.append(f"## Upcoming Events\n{events_lines}")

        if memory_ctx.preferences:
            prefs_lines = "\n".join(
                f"- {p['domain']}/{p['key']}: {p['value']}"
                for p in memory_ctx.preferences
            )
            parts.append(f"## Preferences\n{prefs_lines}")

        if memory_ctx.relevant_memories:
            memories_lines = "\n".join(
                f"- {r['content'][:300]}"
                for r in memory_ctx.relevant_memories
            )
            parts.append(f"## Relevant Past Memories\n{memories_lines}")

    return "\n\n".join(parts)


def build_messages(
    message: str,
    history: list[dict],
    memory_ctx: Optional[MemoryContext] = None,
    model: str = "gpt-4o",
) -> list[dict]:
    system = build_system_prompt(memory_ctx, model)
    messages = [{"role": "system", "content": system}]

    for msg in history[-50:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": message})

    return messages
