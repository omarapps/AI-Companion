# RFC-013: File Processing & Document Chunking Strategy

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 3

---

## Summary

This RFC defines how the system handles uploaded documents (PDF, Word, text), extracts their content, chunks large documents to fit within LLM context windows, and selects the most relevant chunks when the user asks questions about a document.

---

## Motivation

Users will upload documents for multiple purposes:
1. **"Summarize this"** → Needs full document understanding
2. **"What does section 3 say about X?"** → Needs targeted retrieval
3. **"Extract the action items"** → Structured extraction from text
4. **"Compare these two documents"** → Multi-document analysis

The challenge: a 50-page PDF might contain 50,000+ tokens — far exceeding most LLM context windows. We need an intelligent chunking and selection strategy.

---

## Design

### Processing Architecture

```
                          ┌──────────────────────────────┐
                          │      FileProcessorService     │
                          │                              │
File Upload ──►           │  ┌─────────┐ ┌───────────┐  │
                          │  │ Parser  │ │  Chunker  │  │
                          │  │ Router  │─│           │  │
                          │  └────┬────┘ └─────┬─────┘  │
                          │       │             │        │
                          │  ┌────▼────┐  ┌─────▼─────┐ │
                          │  │PDF     │  │ Context   │ │
                          │  │Word    │  │ Selector  │ │
                          │  │Text    │  │ (semantic)│ │
                          │  └────────┘  └───────────┘ │
                          └──────────────────────────────┘
```

### Parser Selection

```python
PARSER_REGISTRY = {
    # Text-based
    '.txt':  TextParser,
    '.md':   TextParser,
    '.csv':  TextParser,
    '.json': TextParser,
    '.log':  TextParser,
    '.yaml': TextParser,
    '.yml':  TextParser,
    '.xml':  TextParser,
    
    # Document formats
    '.pdf':  PDFParser,
    '.docx': WordParser,
    
    # Future (Phase 4+)
    # '.xlsx': ExcelParser,
    # '.pptx': PowerPointParser,
}

def get_parser(filename: str) -> BaseParser:
    ext = Path(filename).suffix.lower()
    parser_class = PARSER_REGISTRY.get(ext)
    if not parser_class:
        raise UnsupportedFileTypeError(
            f"File type '{ext}' is not supported. "
            f"Supported types: {', '.join(PARSER_REGISTRY.keys())}"
        )
    return parser_class()
```

### Chunking Strategy Decision

| Strategy | Pros | Cons | Our Choice |
|---|---|---|---|
| Fixed character count | Simple | Breaks mid-sentence | ❌ |
| Sentence-based | Preserves meaning | Variable sizes | ✅ Primary |
| Paragraph-based | Natural sections | Some paragraphs too long | ✅ Fallback |
| Page-based (PDF) | Preserves layout | Arbitrary boundaries | ❌ |
| Semantic (embedding) | Best quality | Slow for large docs | ⚠️ Future |

**Decision:** Sentence-based chunking with paragraph boundaries as natural break points. Chunks target ~3000 tokens with ~200 token overlap.

### Document Context Selection

When a user asks about a document, we don't inject all chunks. Instead:

```
User: "ما هي التوصيات في هذا التقرير؟"

Step 1: Embed the question
Step 2: Compare against all chunk embeddings
Step 3: Select top-K chunks by similarity
Step 4: Inject selected chunks into LLM context
Step 5: LLM answers from the relevant excerpts
```

```python
async def select_relevant_chunks(
    question: str,
    chunks: list[DocumentChunk],
    max_tokens: int = 8000
) -> list[DocumentChunk]:
    """Select chunks most relevant to the user's question."""
    
    # Embed the question
    q_embedding = await embedding_service.embed(question)
    
    # Score each chunk
    scored = []
    for chunk in chunks:
        if not chunk.embedding:
            chunk.embedding = await embedding_service.embed(chunk.text)
        similarity = cosine_similarity(q_embedding, chunk.embedding)
        scored.append((chunk, similarity))
    
    # Sort by relevance
    scored.sort(key=lambda x: x[1], reverse=True)
    
    # Take top chunks within token budget
    selected = []
    remaining = max_tokens
    for chunk, score in scored:
        if score < 0.4:  # Minimum relevance threshold
            break
        tokens = count_tokens(chunk.text)
        if tokens <= remaining:
            selected.append(chunk)
            remaining -= tokens
    
    # Re-order by original position (maintain document flow)
    selected.sort(key=lambda c: c.position)
    
    return selected
```

### Full Document Handling (Summarization)

When the user says "summarize this document" — we need the full content. Strategy:

```
Document too long for single prompt?
    │
    ├── No (< 8000 tokens): Send full text + "Summarize this"
    │
    └── Yes: Map-Reduce summarization
            ├── Map: Summarize each chunk independently
            ├── Reduce: Summarize all chunk summaries together
            └── Return final summary
```

```python
async def summarize_document(document: ParsedDocument, model: str) -> str:
    full_text = document.full_text
    
    if count_tokens(full_text) <= 8000:
        # Direct summarization
        return await llm_complete(
            f"Summarize the following document:\n\n{full_text}",
            model=model
        )
    
    # Map-Reduce for large documents
    chunks = chunk_document(full_text, max_tokens=3000)
    
    # Map: summarize each chunk
    chunk_summaries = []
    for chunk in chunks:
        summary = await llm_complete(
            f"Summarize this section concisely:\n\n{chunk}",
            model=model,
            max_tokens=300
        )
        chunk_summaries.append(summary)
    
    # Reduce: combine summaries
    combined = "\n\n".join(chunk_summaries)
    final_summary = await llm_complete(
        f"Combine these section summaries into one coherent document summary:\n\n{combined}",
        model=model,
        max_tokens=1000
    )
    
    return final_summary
```

---

## Database Schema Addition

```sql
CREATE TABLE uploaded_files (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL DEFAULT 'default_user',
    message_id      TEXT REFERENCES messages(id),
    filename        TEXT NOT NULL,
    mime_type       TEXT NOT NULL,
    size_bytes      INTEGER NOT NULL,
    storage_path    TEXT NOT NULL,
    thumbnail_path  TEXT,
    file_type       TEXT NOT NULL,       -- 'image', 'audio', 'document'
    extracted_text  TEXT,
    chunk_count     INTEGER DEFAULT 0,
    page_count      INTEGER,
    metadata        TEXT,                -- JSON
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE document_chunks (
    id              TEXT PRIMARY KEY,
    file_id         TEXT NOT NULL REFERENCES uploaded_files(id),
    position        INTEGER NOT NULL,    -- Order in document
    text            TEXT NOT NULL,
    token_count     INTEGER,
    embedding_id    TEXT,                -- ChromaDB reference
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_chunks_file ON document_chunks(file_id, position);
```

---

## Security Considerations

| Concern | Mitigation |
|---|---|
| Malicious file upload | Validate MIME type + extension, scan file header magic bytes |
| Path traversal attack | Sanitize filenames, use UUID-based storage names |
| Memory exhaustion (large PDF) | Stream processing, page-by-page, enforce limits |
| Sensitive document content | Files stored locally only, cleanup policy enforced |
| Executable content in docs | Strip macros from Word, disable PDF JavaScript |

---

## Decision

Use **sentence-based chunking** with ~3000 token chunks and 200 token overlap. For Q&A: embed chunks and select top-K by similarity. For summarization: use map-reduce for documents exceeding 8000 tokens. Store chunks in SQLite with ChromaDB embeddings for semantic retrieval. Enforce strict file validation and size limits.
