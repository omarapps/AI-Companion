from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.memory.memory_service import MemoryService

router = APIRouter()


async def get_memory_service(session: AsyncSession = Depends(get_session)) -> MemoryService:
    return MemoryService(session)


@router.get("/api/memory/facts")
async def list_facts(
    category: Optional[str] = None,
    memory: MemoryService = Depends(get_memory_service),
):
    facts = await memory.get_facts(category=category)
    categories = list(set(f["category"] for f in facts))
    return {"facts": facts, "total": len(facts), "categories": categories}


@router.post("/api/memory/facts")
async def create_fact(
    body: dict,
    memory: MemoryService = Depends(get_memory_service),
):
    content = body.get("content", "")
    key = body.get("key", content if content else "")
    value = body.get("value", key)
    fact = await memory.add_fact(
        user_id="default_user",
        category=body.get("category", "personal"),
        key=key,
        value=value,
        confidence=body.get("confidence", 1.0),
    )
    return fact


@router.patch("/api/memory/facts/{fact_id}")
async def update_fact(
    fact_id: str, body: dict,
    memory: MemoryService = Depends(get_memory_service),
):
    fact = await memory.update_fact(fact_id, body)
    if not fact:
        raise HTTPException(status_code=404, detail="Fact not found")
    return fact


@router.delete("/api/memory/facts/{fact_id}")
async def delete_fact(
    fact_id: str,
    memory: MemoryService = Depends(get_memory_service),
):
    deleted = await memory.delete_fact(fact_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Fact not found")
    return {"deleted": True, "id": fact_id}


@router.get("/api/memory/tasks")
async def list_tasks(
    status: Optional[str] = None,
    memory: MemoryService = Depends(get_memory_service),
):
    tasks = await memory.get_tasks(status=status)
    return {"tasks": tasks, "total": len(tasks)}


@router.post("/api/memory/tasks")
async def create_task(
    body: dict,
    memory: MemoryService = Depends(get_memory_service),
):
    title = body.get("title") or body.get("content", "")
    task = await memory.add_task(
        user_id="default_user",
        title=title,
        description=body.get("description"),
        status=body.get("status", "open"),
        priority=body.get("priority", "medium"),
        due_date=datetime.fromisoformat(body["due_date"]) if body.get("due_date") else None,
    )
    return task


@router.patch("/api/memory/tasks/{task_id}")
async def update_task(
    task_id: str, body: dict,
    memory: MemoryService = Depends(get_memory_service),
):
    task = await memory.update_task(task_id, body)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.delete("/api/memory/tasks/{task_id}")
async def delete_task(
    task_id: str,
    memory: MemoryService = Depends(get_memory_service),
):
    deleted = await memory.delete_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"deleted": True, "id": task_id}


@router.get("/api/memory/preferences")
async def list_preferences(
    domain: Optional[str] = None,
    memory: MemoryService = Depends(get_memory_service),
):
    prefs = await memory.get_preferences(domain=domain)
    return {"preferences": prefs, "total": len(prefs)}


@router.post("/api/memory/preferences")
async def create_preference(
    body: dict,
    memory: MemoryService = Depends(get_memory_service),
):
    pref = await memory.add_preference(
        user_id="default_user",
        domain=body.get("domain", "general"),
        key=body.get("key", ""),
        value=body.get("value", ""),
    )
    return pref


@router.delete("/api/memory/preferences/{pref_id}")
async def delete_preference(
    pref_id: str,
    memory: MemoryService = Depends(get_memory_service),
):
    deleted = await memory.delete_preference(pref_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Preference not found")
    return {"deleted": True, "id": pref_id}


@router.get("/api/memory/stats")
async def memory_stats(
    memory: MemoryService = Depends(get_memory_service),
):
    return await memory.get_stats()


@router.get("/api/memory/search")
async def search_memory(
    q: str, limit: int = 5,
    memory: MemoryService = Depends(get_memory_service),
):
    from backend.memory.vector_store import VectorStore
    vs = VectorStore()
    loop = asyncio.get_event_loop()
    results = await loop.run_in_executor(None, vs.search, q, limit)
    return {"results": results, "total": len(results)}


@router.post("/api/memory/export")
async def export_memory(
    memory: MemoryService = Depends(get_memory_service),
):
    facts = await memory.get_facts()
    tasks = await memory.get_tasks()
    events = await memory.get_events()
    prefs = await memory.get_preferences()
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "facts": facts,
        "tasks": tasks,
        "events": events,
        "preferences": prefs,
    }


@router.delete("/api/memory/purge")
async def purge_memory(
    memory: MemoryService = Depends(get_memory_service),
):
    facts = await memory.get_facts()
    tasks = await memory.get_tasks()
    events = await memory.get_events()
    prefs = await memory.get_preferences()

    for f in facts:
        await memory.delete_fact(f["id"])
    for t in tasks:
        await memory.delete_task(t["id"])
    for e in events:
        await memory.delete_event(e["id"])
    for p in prefs:
        await memory.delete_preference(p["id"])

    return {"purged": True, "facts_deleted": len(facts), "tasks_deleted": len(tasks),
            "events_deleted": len(events), "preferences_deleted": len(prefs)}
