from __future__ import annotations

from backend.core.local_rag import LocalRAG
from fastapi import APIRouter, HTTPException

router = APIRouter()
rag = LocalRAG()


@router.post("/api/rag/index")
async def index_directory(body: dict):
    directory = body.get("directory", "")
    extensions = body.get("extensions")
    if not directory:
        raise HTTPException(status_code=400, detail="Directory path required")
    exts = set(extensions) if extensions else None
    count = rag.index_directory(directory, exts)
    return {"indexed": count, "directory": directory}


@router.get("/api/rag/search")
async def search_rag(query: str, top_k: int = 5):
    if not query:
        raise HTTPException(status_code=400, detail="Query required")
    results = rag.search(query, top_k=top_k)
    return {"results": results, "total": len(results)}


@router.get("/api/rag/status")
async def rag_status():
    return {"status": "active"}
