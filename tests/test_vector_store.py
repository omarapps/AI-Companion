from __future__ import annotations

from datetime import datetime, timezone, timedelta

import pytest
from backend.memory.vector_store import VectorStore


def test_calculate_importance_short():
    score = VectorStore.calculate_importance("Hello")
    assert score == 0.3


def test_calculate_importance_long():
    score = VectorStore.calculate_importance("A" * 150)
    assert score == 0.4


def test_calculate_importance_with_facts():
    score = VectorStore.calculate_importance("A" * 50, has_facts=True)
    assert score == 0.5


def test_calculate_importance_with_tasks():
    score = VectorStore.calculate_importance("A" * 50, has_tasks=True)
    assert score == 0.5


def test_calculate_importance_capped():
    score = VectorStore.calculate_importance("A" * 350, has_facts=True, has_tasks=True)
    assert score == pytest.approx(0.9, rel=1e-3)


def test_recency_score_now():
    score = VectorStore.recency_score(datetime.now(timezone.utc))
    assert score > 0.99


def test_recency_score_old():
    old = datetime.now(timezone.utc) - timedelta(days=30)
    score = VectorStore.recency_score(old)
    assert 0.4 < score < 0.6


def test_should_embed_normal():
    assert VectorStore.should_embed("I like programming in Python") is True


def test_should_embed_short():
    assert VectorStore.should_embed("Hi") is False


def test_should_embed_greeting():
    assert VectorStore.should_embed("مرحباً") is False
    assert VectorStore.should_embed("hello") is False
