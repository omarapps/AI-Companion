# RFC-026: Multi-Agent Coordination

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 6

---

## Summary

This RFC defines the multi-agent system where specialized AI agents (researcher, coder, writer, analyst) collaborate on complex tasks under an orchestrator that decomposes work, manages dependencies, and merges results.

---

## Motivation

Some tasks are too complex for a single LLM call:
- "Research the latest AI trends and write me a 5-page report" requires: web search → reading → synthesis → writing
- "Build me a budget spreadsheet from my bank statements" requires: file parsing → data extraction → analysis → formatting
- "Prepare for tomorrow's meeting with Ahmed" requires: calendar lookup → memory search → email search → summary writing

Multi-agent coordination handles these naturally by decomposing tasks into specialized sub-tasks.

---

## Design

### Why Custom Framework (Not LangChain Agents / CrewAI)

| Alternative | Why Rejected |
|---|---|
| LangChain Agents | Heavy dependency, complex abstractions, overkill for our needs |
| CrewAI | External dependency, opinionated, doesn't align with our architecture |
| AutoGen | Microsoft-specific, complex multi-turn patterns |
| **Custom lightweight orchestrator** ✅ | Minimal deps, full control, integrates with existing services |

### Agent Roles

| Agent | Capabilities | Tools |
|---|---|---|
| **Researcher** | Web search, URL reading, summarization | `web_search`, `read_url`, `summarize` |
| **Writer** | Document creation, formatting, translation | `format_doc`, `translate`, `template` |
| **Coder** | Code generation, review, sandboxed execution | `generate_code`, `execute_sandbox`, `review` |
| **Analyst** | Data analysis, comparison, trend detection | `analyze_data`, `compare`, `chart` |

### Task Decomposition

```python
DECOMPOSITION_PROMPT = """
You are a task planner. Decompose this user request into sub-tasks.

Request: "{user_request}"

Available agents: researcher, writer, coder, analyst

Return JSON array of tasks:
[
  {
    "id": "task_1",
    "role": "researcher",
    "instruction": "what to do",
    "dependencies": []          // IDs of tasks that must complete first
  },
  {
    "id": "task_2", 
    "role": "writer",
    "instruction": "...",
    "dependencies": ["task_1"]  // Needs researcher results first
  }
]

Rules:
- Minimize number of tasks (max 5)
- Use dependencies when one task needs another's output
- Each task should be self-contained with its dependencies
"""
```

### Execution Flow

```
1. User request → LLM decomposes into task DAG
2. Topological sort → determine execution order
3. Execute tasks respecting dependencies:
   - Independent tasks run in parallel
   - Dependent tasks wait for prerequisites
4. Each agent gets:
   - Its specific instruction
   - Context from completed dependencies
   - Access to its tools
5. Orchestrator merges all results
6. Final LLM call synthesizes coherent response
```

### Result Merging

```python
MERGE_PROMPT = """
You received results from multiple specialized agents for this request:
Original request: "{original_request}"

Agent results:
{formatted_results}

Synthesize a single coherent response that:
1. Combines all agent outputs logically
2. Removes redundancy
3. Maintains a natural conversational tone
4. Is presented in the user's preferred language
"""
```

### Error Handling

```python
async def execute_with_retry(agent, task, context, max_retries=2):
    for attempt in range(max_retries + 1):
        try:
            result = await asyncio.wait_for(
                agent.execute(task, context),
                timeout=config.AGENT_TASK_TIMEOUT
            )
            return result
        except asyncio.TimeoutError:
            if attempt == max_retries:
                return f"[Agent {agent.role} timed out after {config.AGENT_TASK_TIMEOUT}s]"
        except Exception as e:
            if attempt == max_retries:
                return f"[Agent {agent.role} failed: {str(e)}]"
    # Orchestrator continues with partial results
```

---

## Decision

Build a **custom lightweight multi-agent orchestrator**. LLM decomposes complex requests into a task DAG with 4 agent roles (researcher, writer, coder, analyst). Tasks execute in topological order with parallel execution for independent tasks. Each agent has role-specific tools. Results are merged by a final LLM synthesis call. Failed agents produce partial results — the system degrades gracefully.
