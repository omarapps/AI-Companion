from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from backend.config import AppConfig
from backend.memory.vector_store import VectorStore
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class LocalRAG:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()
        self._vector_store: Optional[VectorStore] = None

    @property
    def vector_store(self) -> VectorStore:
        if self._vector_store is None:
            self._vector_store = VectorStore(self.config)
        return self._vector_store

    def index_file(self, file_path: str, content: str) -> bool:
        try:
            path = Path(file_path)
            doc_id = f"rag_{path.stem}"
            self.vector_store.add_memory(
                memory_id=doc_id,
                text=content[:2000],
                metadata={
                    "source": str(file_path),
                    "type": "document",
                    "rag": True,
                    "filename": path.name,
                },
            )
            logger.info("rag_indexed", file=path.name)
            return True
        except Exception as e:
            logger.warning("rag_index_failed", file=file_path, error=str(e))
            return False

    def index_directory(self, directory: str, extensions: Optional[set[str]] = None) -> int:
        if not extensions:
            extensions = {".txt", ".md", ".pdf", ".docx", ".csv", ".json", ".py", ".js", ".ts", ".html", ".css"}
        path = Path(directory)
        if not path.is_dir():
            return 0
        count = 0
        for fpath in path.rglob("*"):
            if fpath.is_file() and fpath.suffix.lower() in extensions:
                try:
                    content = fpath.read_text(encoding="utf-8", errors="replace")
                    if content.strip():
                        self.index_file(str(fpath), content[:2000])
                        count += 1
                except Exception:
                    continue
        logger.info("rag_directory_indexed", dir=directory, count=count)
        return count

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        return self.vector_store.search(query, top_k=top_k)
