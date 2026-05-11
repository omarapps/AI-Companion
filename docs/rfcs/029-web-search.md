# RFC-029: Web Search Strategy

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 4 / Phase 6  
> **Gap Reference:** GAP-1 from gap-analysis.md

---

## Summary

This RFC defines how the companion searches the web for real-time information, summarizes findings, and enforces safe-search policies for child users.

---

## Motivation

The README lists web search as a core functional capability (§البحث والويب):
1. Execute web searches when needed
2. Summarize search results
3. Extract useful information from web pages
4. Support safe search when protection policies are active

Without web search, the companion cannot answer questions about current events, look up factual information, or assist the Researcher agent (Phase 6).

---

## Design

### Why DuckDuckGo + SearXNG (Not Google)

| Alternative | Why Rejected/Accepted |
|---|---|
| Google Custom Search API | Costs money ($5/1000 queries), tracks users |
| Bing Search API | Costs money, Microsoft tracking |
| **DuckDuckGo** ✅ (primary) | Free, no tracking, easy API, good results |
| **SearXNG** ✅ (self-hosted) | Maximum privacy, aggregates multiple engines, free |
| Brave Search API | Good but requires API key |

### When to Search

The LLM decides autonomously when web search is needed:

```
User question → LLM evaluates:
    ├── "What time is the match today?" → SEARCH (time-sensitive)
    ├── "What's the capital of France?" → NO SEARCH (common knowledge)
    ├── "Latest news about AI?" → SEARCH (current events)
    ├── "What did I say yesterday?" → NO SEARCH (memory retrieval)
    └── "Compare React vs Vue in 2026" → SEARCH (needs current data)
```

This is implemented via LLM function calling — the model invokes `web_search` tool when it decides fresh data is needed.

### Privacy Considerations

| Safeguard | Implementation |
|---|---|
| No tracking | DuckDuckGo + SearXNG by default |
| Search queries not logged in full | Only query hash stored in audit log |
| Results not cached long-term | In-memory cache (1 hour TTL) |
| Child searches filtered | Safe search + domain blocklist + LLM filter |
| Self-hosted option | SearXNG can run locally in Docker |

---

## Decision

Use **DuckDuckGo** as the default search provider (free, private) with **SearXNG** as an optional self-hosted alternative. Web search is implemented as an **LLM function call tool** — the model decides when to search. Content extraction uses **trafilatura** for clean text from web pages. Child users get **triple-layer filtering**: provider safe-search, domain blocklist, and LLM content check.
