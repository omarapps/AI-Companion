from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.memory.memory_service import MemoryService, MemoryContext, VECTOR_SEARCH_TOP_K


@pytest.mark.asyncio
async def test_memory_context_creation():
    ctx = MemoryContext()
    assert ctx.user_facts == []
    assert ctx.active_tasks == []
    assert ctx.upcoming_events == []
    assert ctx.recent_messages == []
    assert ctx.relevant_memories == []
    assert ctx.preferences == []
    assert ctx.token_estimate == 0


@pytest.mark.asyncio
@patch("backend.memory.memory_service.VectorStore")
async def test_get_context_for_prompt_populates_all_fields(MockVectorStore):
    session = AsyncMock()
    svc = MemoryService(session)

    # Mock repos
    svc.fact_repo.list = AsyncMock(return_value=[])
    svc.task_repo.list = AsyncMock(return_value=[])
    svc.event_repo.list = AsyncMock(return_value=[])
    svc.pref_repo.list = AsyncMock(return_value=[])
    svc.conv_repo.get_messages = AsyncMock(return_value=([], False))

    ctx = await svc.get_context_for_prompt("conv_1")

    assert isinstance(ctx, MemoryContext)
    assert ctx.user_facts == []
    assert ctx.active_tasks == []
    assert ctx.recent_messages == []


@pytest.mark.asyncio
@patch("backend.memory.memory_service.VectorStore")
async def test_get_context_for_prompt_token_estimate(MockVectorStore):
    session = AsyncMock()
    svc = MemoryService(session)

    class MockFact:
        category, key, value, confidence = "personal", "name", "Ahmed", 0.9

    class MockTask:
        title, priority, due_date = "Test task", "high", None

    svc.fact_repo.list = AsyncMock(return_value=[MockFact()])
    svc.task_repo.list = AsyncMock(return_value=[MockTask()])
    svc.event_repo.list = AsyncMock(return_value=[])
    svc.pref_repo.list = AsyncMock(return_value=[])
    svc.conv_repo.get_messages = AsyncMock(return_value=([], False))

    ctx = await svc.get_context_for_prompt("conv_1")
    # 1 fact (30) + 1 task (25) = 55
    assert ctx.token_estimate >= 55


@pytest.mark.asyncio
@patch("backend.memory.memory_service.VectorStore")
async def test_fact_crud(MockVectorStore):
    session = AsyncMock()
    svc = MemoryService(session)

    svc.fact_repo.list = AsyncMock(return_value=[])
    svc.fact_repo.create = AsyncMock(return_value=MagicMock(
        id="fact_1", category="personal", key="name", value="Ahmed",
        confidence=0.9, source_summary=None,
        learned_at=None, updated_at=None,
    ))
    svc.fact_repo.update = AsyncMock(return_value=MagicMock(
        id="fact_1", category="personal", key="name", value="New",
        confidence=1.0, source_summary=None,
        learned_at=None, updated_at=None,
    ))
    svc.fact_repo.delete = AsyncMock(return_value=True)

    facts = await svc.get_facts()
    assert facts == []

    fact = await svc.add_fact("default_user", "personal", "name", "Ahmed")
    assert fact["key"] == "name"

    updated = await svc.update_fact("fact_1", {"value": "New"})
    assert updated["value"] == "New"

    deleted = await svc.delete_fact("fact_1")
    assert deleted is True
