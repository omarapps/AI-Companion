from __future__ import annotations

import math
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)

_embedding_model = None


def _get_model(config: AppConfig):
    global _embedding_model
    if _embedding_model is None:
        try:
            from sentence_transformers import SentenceTransformer
            model_name = getattr(config, "EMBEDDING_MODEL", "all-MiniLM-L6-v2")
            _embedding_model = SentenceTransformer(model_name)
            logger.info("embedding_model_loaded", model=model_name)
        except Exception as e:
            logger.warning("embedding_model_failed", error=str(e))
            return None
    return _embedding_model


class VectorStore:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()
        self._collection = None
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import chromadb
                persist_dir = Path(self.config.DATA_DIR) / "chromadb"
                persist_dir.mkdir(parents=True, exist_ok=True)
                self._client = chromadb.PersistentClient(path=str(persist_dir))
            except Exception as e:
                logger.warning("chromadb_init_failed", error=str(e))
                return None
        return self._client

    def _get_collection(self, name: str = "conversation_memories"):
        client = self._get_client()
        if client is None:
            return None
        if self._collection is None:
            try:
                self._collection = client.get_or_create_collection(name=name)
            except Exception as e:
                logger.warning("chromadb_collection_failed", error=str(e))
                return None
        return self._collection

    def embed(self, text: str) -> Optional[list[float]]:
        model = _get_model(self.config)
        if model is None:
            return None
        try:
            return model.encode(text).tolist()
        except Exception as e:
            logger.warning("embedding_failed", error=str(e))
            return None

    def embed_batch(self, texts: list[str]) -> Optional[list[list[float]]]:
        model = _get_model(self.config)
        if model is None:
            return None
        try:
            return model.encode(texts).tolist()
        except Exception as e:
            logger.warning("embedding_batch_failed", error=str(e))
            return None

    def add_memory(self, memory_id: str, text: str, metadata: dict) -> bool:
        collection = self._get_collection()
        if collection is None:
            return False
        embedding = self.embed(text)
        if embedding is None:
            return False
        try:
            collection.add(
                ids=[memory_id],
                embeddings=[embedding],
                documents=[text],
                metadatas=[metadata],
            )
            return True
        except Exception as e:
            logger.warning("chromadb_add_failed", error=str(e))
            return False

    def search(self, query: str, n_results: int = 5, threshold: float = 0.65) -> list[dict]:
        collection = self._get_collection()
        if collection is None:
            return []
        embedding = self.embed(query)
        if embedding is None:
            return []
        try:
            results = collection.query(
                query_embeddings=[embedding],
                n_results=n_results,
            )
            return self._format_results(results)
        except Exception as e:
            logger.warning("chromadb_search_failed", error=str(e))
            return []

    def search_by_text(self, query_text: str, n_results: int = 5) -> list[dict]:
        collection = self._get_collection()
        if collection is None:
            return []
        try:
            results = collection.query(
                query_texts=[query_text],
                n_results=n_results,
            )
            return self._format_results(results)
        except Exception as e:
            logger.warning("chromadb_search_text_failed", error=str(e))
            return []

    def delete_memory(self, memory_id: str) -> bool:
        collection = self._get_collection()
        if collection is None:
            return False
        try:
            collection.delete(ids=[memory_id])
            return True
        except Exception as e:
            logger.warning("chromadb_delete_failed", error=str(e))
            return False

    def count(self) -> int:
        collection = self._get_collection()
        if collection is None:
            return 0
        try:
            return collection.count()
        except Exception:
            return 0

    @staticmethod
    def _format_results(results) -> list[dict]:
        formatted = []
        if not results or not results.get("ids"):
            return formatted
        for i, doc_id in enumerate(results["ids"][0]):
            item = {
                "id": doc_id,
                "content": results["documents"][0][i] if results.get("documents") else "",
                "relevance_score": results["distances"][0][i] if results.get("distances") else 0,
            }
            if results.get("metadatas"):
                item["metadata"] = results["metadatas"][0][i]
            formatted.append(item)
        return formatted

    @staticmethod
    def calculate_importance(text: str, has_facts: bool = False, has_tasks: bool = False) -> float:
        score = 0.3
        if len(text) > 100:
            score += 0.1
        if len(text) > 300:
            score += 0.1
        if has_facts:
            score += 0.2
        if has_tasks:
            score += 0.2
        return min(score, 1.0)

    @staticmethod
    def recency_score(timestamp: datetime, half_life_days: int = 30) -> float:
        age_days = (datetime.now(timezone.utc) - timestamp).total_seconds() / 86400
        return math.exp(-0.693 * age_days / half_life_days)

    @staticmethod
    def should_embed(message: str) -> bool:
        if len(message.strip()) < 20:
            return False
        greetings = ["مرحباً", "أهلاً", "hello", "hi", "hey", "شكراً", "thank"]
        if message.strip().lower() in greetings:
            return False
        return True

    def is_available(self) -> bool:
        return self._get_collection() is not None
