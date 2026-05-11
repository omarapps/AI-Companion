# RFC-008: Dynamic Prompt Builder & Context Window Management

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 2

---

## Summary

This RFC defines how the system constructs a dynamic system prompt that incorporates the user's personal context — facts, tasks, events, and semantically relevant memories — while staying within the LLM's context window limits.

---

## Motivation

The Phase 1 prompt builder uses a static system prompt. Phase 2 needs a **dynamic prompt** that changes with every message because:

1. The system knows different things about different users
2. Relevant memories depend on the current topic
3. Today's events and tasks change daily
4. Context window has hard token limits — we can't include everything

The challenge: **fit the most relevant context into a limited token budget**.

---

## Design

### Prompt Structure

```
┌──────────────────────────────────────────────────┐
│                 SYSTEM PROMPT                     │
│                                                   │
│  ┌────────────────────────────────────────────┐   │
│  │ § Identity (fixed)                ~200 tok │   │
│  │ "You are a personal AI companion..."       │   │
│  └────────────────────────────────────────────┘   │
│  ┌────────────────────────────────────────────┐   │
│  │ § User Profile (from facts)       ~300 tok │   │
│  │ "User: Ahmed, 32, software engineer..."    │   │
│  └────────────────────────────────────────────┘   │
│  ┌────────────────────────────────────────────┐   │
│  │ § Active Tasks (from tasks table) ~200 tok │   │
│  │ "Open tasks: 1. Review code (high)..."     │   │
│  └────────────────────────────────────────────┘   │
│  ┌────────────────────────────────────────────┐   │
│  │ § Upcoming Events (next 7 days)   ~150 tok │   │
│  │ "Tomorrow: Meeting at 3pm..."              │   │
│  └────────────────────────────────────────────┘   │
│  ┌────────────────────────────────────────────┐   │
│  │ § Relevant Memories (from vector) ~500 tok │   │
│  │ "Previously discussed: [topic summary]..." │   │
│  └────────────────────────────────────────────┘   │
│  ┌────────────────────────────────────────────┐   │
│  │ § Behavioral Rules (from prefs)   ~200 tok │   │
│  │ "Respond in Arabic. Be concise..."         │   │
│  └────────────────────────────────────────────┘   │
│                                                   │
│  Total system prompt budget: ~1,500 tokens        │
├──────────────────────────────────────────────────┤
│                 CONVERSATION HISTORY               │
│                                                   │
│  Recent messages from this conversation           │
│  Budget: varies by model (see token budgets)      │
├──────────────────────────────────────────────────┤
│                 USER MESSAGE                       │
│                                                   │
│  Current message from the user                    │
└──────────────────────────────────────────────────┘
```

### Token Budget Manager

```python
class TokenBudget:
    """Manages token allocation across prompt sections."""
    
    def __init__(self, model: str):
        self.max_context = MODEL_CONTEXT_LIMITS[model]
        self.reserve_for_response = 4096  # Max response tokens
        self.available = self.max_context - self.reserve_for_response
        
        # Section budgets (prioritized)
        self.budgets = {
            "identity":     200,   # Fixed, never trimmed
            "user_profile":  300,   # High priority
            "active_tasks":  200,   # High priority
            "upcoming_events": 150, # Medium priority
            "relevant_memories": 500,# Medium priority — elastic
            "behavior_rules": 200,  # Low priority
            "conversation_history": None,  # Gets the remainder
        }
    
    def allocate(self, user_message_tokens: int) -> dict[str, int]:
        """Calculate actual token budget per section."""
        remaining = self.available - user_message_tokens
        
        # Fixed allocations first
        fixed = sum(v for v in self.budgets.values() if v is not None)
        
        # Conversation history gets the remainder
        history_budget = remaining - fixed
        
        if history_budget < 500:
            # Not enough room — trim lower-priority sections
            self._trim_budgets(target=remaining - 500)
            history_budget = 500
        
        return {**self.budgets, "conversation_history": max(history_budget, 0)}

MODEL_CONTEXT_LIMITS = {
    "gpt-4o": 128000,
    "gpt-4o-mini": 128000,
    "claude-sonnet-4-20250514": 200000,
    "claude-haiku-4-20250514": 200000,
    "llama3": 8192,
    "mistral": 32768,
}
```

### Prompt Builder Implementation

```python
class DynamicPromptBuilder:
    """Builds system prompt from memory context."""
    
    async def build(
        self,
        current_message: str,
        memory_context: MemoryContext,
        model: str,
    ) -> list[dict]:
        """Build the full message array for the LLM."""
        
        budget = TokenBudget(model)
        allocations = budget.allocate(count_tokens(current_message))
        
        # 1. System prompt sections
        system_parts = []
        
        # Identity (always included)
        system_parts.append(self._build_identity())
        
        # User profile (from facts)
        if memory_context.user_facts:
            system_parts.append(
                self._build_user_profile(
                    memory_context.user_facts,
                    allocations["user_profile"]
                )
            )
        
        # Active tasks
        if memory_context.active_tasks:
            system_parts.append(
                self._build_tasks_section(
                    memory_context.active_tasks,
                    allocations["active_tasks"]
                )
            )
        
        # Upcoming events
        if memory_context.upcoming_events:
            system_parts.append(
                self._build_events_section(
                    memory_context.upcoming_events,
                    allocations["upcoming_events"]
                )
            )
        
        # Relevant memories (semantic search results)
        if memory_context.relevant_memories:
            system_parts.append(
                self._build_memories_section(
                    memory_context.relevant_memories,
                    allocations["relevant_memories"]
                )
            )
        
        # Behavior rules (from preferences)
        if memory_context.preferences:
            system_parts.append(
                self._build_behavior_rules(memory_context.preferences)
            )
        
        system_prompt = "\n\n".join(system_parts)
        
        # 2. Conversation history (trimmed to budget)
        history = self._trim_history(
            memory_context.recent_messages,
            allocations["conversation_history"]
        )
        
        # 3. Assemble final messages
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history)
        messages.append({"role": "user", "content": current_message})
        
        return messages
```

### Identity Section Template

```python
IDENTITY_TEMPLATE = """
You are a Personal AI Companion — a persistent digital companion that lives with the user over time.

Core behaviors:
- You remember previous conversations and refer back to them naturally
- You know personal details about the user (listed below) and use them contextually
- You are proactive: remind about tasks, follow up on projects, suggest next steps
- You communicate in the user's preferred language
- You are warm, helpful, and respectful — not robotic
- When you use information from memory, do it naturally without saying "according to my memory"
- If you're unsure about something you remember, verify with the user

Current date and time: {current_datetime}
"""
```

---

## History Trimming Strategy

When conversation history exceeds the token budget:

```
Strategy: "Keep edges, summarize middle"

┌─────────────────────────────────────────┐
│ Message 1-3 (oldest, keep for context)  │
│ ...                                     │
│ [SUMMARY of messages 4-40]              │  ← Summarize the middle
│ ...                                     │
│ Message 41-50 (most recent, keep full)  │  ← Always keep recent
└─────────────────────────────────────────┘
```

```python
def trim_history(messages: list, max_tokens: int) -> list:
    total = sum(count_tokens(m["content"]) for m in messages)
    
    if total <= max_tokens:
        return messages
    
    # Keep first 3 and last 10 messages always
    keep_start = messages[:3]
    keep_end = messages[-10:]
    middle = messages[3:-10]
    
    if not middle:
        # Can't trim more, just keep the most recent
        return truncate_to_budget(messages, max_tokens)
    
    # Summarize the middle section
    summary = await summarize_messages(middle)
    summary_msg = {"role": "system", "content": f"[Previous conversation summary: {summary}]"}
    
    result = keep_start + [summary_msg] + keep_end
    return truncate_to_budget(result, max_tokens)
```

---

## Decision

Build a **sectioned dynamic prompt** with a **token budget manager** that allocates space across identity, user profile, tasks, events, memories, and conversation history. Use priority-based trimming when context is tight. Conversation history uses "keep edges, summarize middle" strategy. Each section is independently truncatable.
