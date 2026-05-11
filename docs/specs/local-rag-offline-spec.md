# Local RAG & Offline Mode Specification — Phase 6

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09

---

## 1. Local RAG Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    RAG Engine                                 │
│                                                              │
│  ┌───────────────────────────────────────────────────────┐   │
│  │              Document Ingestion Pipeline               │   │
│  │                                                       │   │
│  │  Folder Scanner → File Parser → Chunker → Embedder   │   │
│  │       │              │            │          │        │   │
│  │       ▼              ▼            ▼          ▼        │   │
│  │  [Watched    [PDF/DOCX/   [Overlapping  [sentence-   │   │
│  │   folders]    TXT/MD]      chunks]       transformers]│   │
│  └──────────────────────────────┬────────────────────────┘   │
│                                 ▼                            │
│  ┌──────────────────────────────────────────────────────┐    │
│  │          ChromaDB (extended from Phase 2)             │    │
│  │  Collection: "user_documents"                        │    │
│  │  Metadata: source_file, page, chunk_index, date      │    │
│  └──────────────────────────────┬───────────────────────┘    │
│                                 │                            │
│  ┌──────────────────────────────▼───────────────────────┐    │
│  │              RAG Query Engine                         │    │
│  │                                                       │    │
│  │  User Question → Embed → Similarity Search → Top-K   │    │
│  │       → Build Context → LLM Answer + Citations       │    │
│  └───────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────┘
```

---

## 2. Document Ingestion

### 2.1 Supported Formats

| Format | Parser | Chunking Strategy |
|---|---|---|
| `.txt`, `.md` | Direct UTF-8 read | Paragraph-based |
| `.pdf` | PyMuPDF (fitz) | Page-aware, 500-token chunks |
| `.docx` | python-docx | Paragraph-based |
| `.csv` | pandas | Row-based with headers |
| `.json` | json stdlib | Key-path based |
| `.html` | BeautifulSoup | Content extraction, tag-aware |

### 2.2 Chunking Configuration

```python
class ChunkingConfig(BaseModel):
    chunk_size: int = 500           # Tokens per chunk
    chunk_overlap: int = 50         # Overlapping tokens
    min_chunk_size: int = 100       # Discard tiny chunks
    separator: str = "\n\n"         # Primary split point
    
CHUNKING_PIPELINE = """
Document → Split by separator → 
    Merge small chunks → Split large chunks → 
    Add overlap → Add metadata → Embed
"""
```

### 2.3 Indexing Pipeline

```python
class RAGIndexer:
    async def index_file(self, file_path: str, user_id: str) -> IndexResult:
        # Parse document
        parser = self._get_parser(file_path)
        text = await parser.extract_text(file_path)
        
        # Chunk
        chunks = self.chunker.split(text, self.config)
        
        # Embed and store
        for i, chunk in enumerate(chunks):
            embedding = self.embedder.encode(chunk.text)
            
            await self.vector_store.add(
                collection="user_documents",
                id=f"{file_path}::chunk_{i}",
                embedding=embedding,
                document=chunk.text,
                metadata={
                    "user_id": user_id,
                    "source_file": file_path,
                    "filename": Path(file_path).name,
                    "page": chunk.page,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "indexed_at": datetime.utcnow().isoformat(),
                }
            )
        
        return IndexResult(file=file_path, chunks=len(chunks), status="success")
    
    async def index_folder(self, folder_path: str, user_id: str, recursive: bool = True):
        supported = {".txt", ".md", ".pdf", ".docx", ".csv", ".json", ".html"}
        results = []
        
        for path in Path(folder_path).rglob("*") if recursive else Path(folder_path).glob("*"):
            if path.suffix.lower() in supported and path.is_file():
                result = await self.index_file(str(path), user_id)
                results.append(result)
        
        return results
```

---

## 3. RAG Query Engine

```python
class RAGQueryEngine:
    async def query(self, question: str, user_id: str, top_k: int = 5) -> RAGAnswer:
        # Embed question
        q_embedding = self.embedder.encode(question)
        
        # Search vector store
        results = await self.vector_store.query(
            collection="user_documents",
            query_embedding=q_embedding,
            n_results=top_k,
            where={"user_id": user_id},
        )
        
        # Build context
        context_parts = []
        sources = []
        for doc, metadata, score in results:
            context_parts.append(f"[Source: {metadata['filename']}, p.{metadata.get('page', '?')}]\n{doc}")
            sources.append({
                "file": metadata["source_file"],
                "filename": metadata["filename"],
                "page": metadata.get("page"),
                "relevance": score,
            })
        
        context = "\n\n---\n\n".join(context_parts)
        
        # LLM answer with citations
        answer = await llm_router.complete(messages=[
            {"role": "system", "content": RAG_SYSTEM_PROMPT},
            {"role": "user", "content": f"Context from user's documents:\n{context}\n\nQuestion: {question}"}
        ])
        
        return RAGAnswer(
            answer=answer.content,
            sources=sources,
            confidence=self._calc_confidence(results),
        )

RAG_SYSTEM_PROMPT = """You answer questions based ONLY on the provided document context.
- Cite your sources using [filename, page X] format.
- If the context doesn't contain the answer, say so honestly.
- Support Arabic and English questions and answers.
- Keep answers concise and accurate."""
```

---

## 4. Offline Mode — Ollama Integration

### 4.1 Architecture

```
┌─────────────────────────────────────────┐
│              LLM Router (Phase 1)        │
│                                         │
│  Online mode:                           │
│    Primary: OpenAI/Anthropic/Gemini     │
│    Fallback chain: provider → provider  │
│                                         │
│  Offline mode (auto-detected):          │
│    Primary: Ollama (local)              │
│    Models: llama3, mistral, qwen2       │
│                                         │
│  Hybrid mode:                           │
│    Embedding: always local              │
│    Classification: local (small model)  │
│    Generation: remote (quality) or      │
│                local (privacy/offline)  │
└─────────────────────────────────────────┘
```

### 4.2 Online/Offline Detection

```python
class ConnectivityMonitor:
    def __init__(self):
        self._is_online = True
        self._last_check = 0
    
    async def check(self) -> bool:
        now = time.time()
        if now - self._last_check < 30:  # Cache for 30s
            return self._is_online
        
        try:
            async with aiohttp.ClientSession() as session:
                await session.head("https://api.openai.com", timeout=5)
            self._is_online = True
        except:
            self._is_online = False
        
        self._last_check = now
        return self._is_online

# LLM Router integration
async def route_request(self, messages, preferred_model=None):
    if not await self.connectivity.check():
        # Offline → use Ollama
        return await self._call_ollama(messages)
    
    if preferred_model:
        return await self._call_provider(preferred_model, messages)
    
    # Online → use best available
    return await self._call_with_fallback(messages)
```

### 4.3 Ollama Provider

```python
class OllamaProvider:
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
    
    async def complete(self, messages: list, model: str = "llama3") -> str:
        async with aiohttp.ClientSession() as session:
            resp = await session.post(
                f"{self.base_url}/api/chat",
                json={"model": model, "messages": messages, "stream": False},
            )
            data = await resp.json()
            return data["message"]["content"]
    
    async def list_models(self) -> list[str]:
        async with aiohttp.ClientSession() as session:
            resp = await session.get(f"{self.base_url}/api/tags")
            data = await resp.json()
            return [m["name"] for m in data.get("models", [])]
    
    async def is_available(self) -> bool:
        try:
            await self.list_models()
            return True
        except:
            return False
```

### 4.4 Memory Sync on Reconnect

```python
async def sync_on_reconnect():
    """Sync locally-generated data after coming back online."""
    # Find items created during offline period
    offline_start = await get_last_online_timestamp()
    
    # Re-process with better models if needed
    offline_extractions = await memory_repo.get_since(offline_start, source="ollama")
    
    for extraction in offline_extractions:
        # Re-validate facts with stronger model
        validated = await llm_router.complete(
            messages=[{"role": "user", "content": f"Verify this fact: {extraction.content}"}],
            model="gpt-4o-mini",
        )
        # Update confidence scores
        extraction.confidence = float(validated.metadata.get("confidence", extraction.confidence))
        await memory_repo.update(extraction)
```

---

## 5. API Endpoints

### RAG

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/rag/index` | Index a file or folder |
| POST | `/api/rag/query` | Query the knowledge base |
| GET | `/api/rag/sources` | List indexed sources |
| DELETE | `/api/rag/sources/{id}` | Remove indexed source |
| GET | `/api/rag/stats` | Index statistics |

### Ollama

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/ollama/status` | Ollama availability |
| GET | `/api/ollama/models` | List local models |
| POST | `/api/ollama/pull` | Download a model |
| GET | `/api/connectivity` | Online/offline status |

---

## 6. Database Schema

```sql
CREATE TABLE rag_sources (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL,
    file_path       TEXT NOT NULL,
    filename        TEXT NOT NULL,
    file_type       TEXT NOT NULL,
    file_size       INTEGER,
    chunk_count     INTEGER DEFAULT 0,
    status          TEXT DEFAULT 'indexed',  -- indexed/error/stale
    indexed_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME
);

CREATE INDEX idx_rag_user ON rag_sources(user_id);
CREATE INDEX idx_rag_status ON rag_sources(status);
```

---

## 7. Configuration

```bash
# RAG
RAG_ENABLED=true
RAG_CHUNK_SIZE=500
RAG_CHUNK_OVERLAP=50
RAG_TOP_K=5
RAG_COLLECTION=user_documents
RAG_AUTO_INDEX_FOLDERS=          # Comma-separated paths

# Ollama
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_DEFAULT_MODEL=llama3
OLLAMA_FALLBACK_MODEL=mistral

# Connectivity
CONNECTIVITY_CHECK_INTERVAL=30
AUTO_SWITCH_OFFLINE=true
SYNC_ON_RECONNECT=true
```
