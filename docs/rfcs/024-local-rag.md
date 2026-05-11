# RFC-024: Local RAG Knowledge Base

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 6

---

## Summary

This RFC defines the local RAG (Retrieval-Augmented Generation) system that indexes the user's documents into a searchable vector store, enabling the companion to answer questions from the user's own files with source citations.

---

## Motivation

Phase 2 introduced semantic memory for conversations. Phase 6 extends this to the user's entire document library:
1. "What did the contract say about payment terms?" → searches indexed PDFs
2. "Summarize my project notes from last month" → retrieves relevant markdown files
3. "What was the decision in the meeting minutes?" → finds the right document

This creates a **"second brain"** — the companion becomes an expert on everything the user has ever written or received.

---

## Design

### Why Extend ChromaDB (Not New Vector DB)

| Alternative | Why Rejected |
|---|---|
| Separate Pinecone/Weaviate | External service, costs money, privacy concerns |
| FAISS | No metadata filtering, no persistence built-in |
| New ChromaDB instance | Unnecessary — same ChromaDB, new collection |
| **ChromaDB new collection** ✅ | Reuse Phase 2 infra, same embedder, metadata filtering |

Phase 2 uses ChromaDB collection `"conversation_memory"`. Phase 6 adds `"user_documents"` — same DB, new namespace.

### Chunking Strategy

```
Document → Parse → Clean → Split → Embed → Store

Split strategy by document type:
- PDF:   Page-aware. Split within pages at paragraph breaks.
         Metadata includes page number for citation.
- DOCX:  Heading-aware. Split at heading boundaries.
         Metadata includes section title.
- MD:    Heading-aware. Split at ## boundaries.
- TXT:   Paragraph-based. Split at double newlines.
- CSV:   Row groups. Bundle 10-20 rows per chunk with headers.

Chunk parameters:
- Target size: 500 tokens (~375 words)
- Overlap: 50 tokens (10%)
- Min chunk: 100 tokens (discard smaller)
```

### Query Pipeline

```
User question: "ما هي شروط الدفع في العقد؟"
    │
    ├──► Detect: Is this a RAG query?
    │    ├── Contains reference to "files", "documents", "contract"
    │    └── Or user explicitly says "ابحث في ملفاتي"
    │
    ├──► Embed question
    │
    ├──► Search ChromaDB "user_documents" collection
    │    ├── Filter by user_id
    │    ├── Return top 5 chunks
    │    └── Include metadata (filename, page, relevance)
    │
    ├──► Build prompt with retrieved context
    │    ├── Context chunks with source attribution
    │    └── Instruction: answer from context only, cite sources
    │
    ├──► LLM generates answer with citations
    │    └── "بحسب العقد (contract.pdf, صفحة 5): شروط الدفع هي..."
    │
    └──► Return answer + source list to frontend
```

### Incremental Indexing

```python
# File watcher (Phase 4 watchdog) triggers re-indexing
async def handle_file_change(event_data: dict):
    path = event_data["path"]
    
    if not is_indexable(path):
        return
    
    # Remove old chunks
    await vector_store.delete(
        collection="user_documents",
        where={"source_file": path}
    )
    
    # Re-index
    await rag_indexer.index_file(path, user_id=event_data.get("user_id"))
```

### RAG + Conversation Hybrid

When the user asks a question, the system decides whether to use:
1. **Conversation memory only** (Phase 2) — for personal facts, preferences
2. **RAG only** — for document-specific questions
3. **Both** — for questions that blend personal context with document knowledge

```python
async def smart_context_builder(question: str, user_id: str):
    # Always: get relevant conversation memories
    conv_memories = await memory_service.search(question, user_id, limit=3)
    
    # Check: does this look like a document query?
    is_doc_query = await classify_query_type(question)
    
    rag_results = []
    if is_doc_query:
        rag_results = await rag_engine.query(question, user_id, top_k=5)
    
    return ContextBundle(
        conversation_memories=conv_memories,
        document_chunks=rag_results,
    )
```

---

## Decision

Extend the existing **ChromaDB** setup with a new `"user_documents"` collection. Use **document-type-aware chunking** (page-aware for PDF, heading-aware for DOCX/MD). Embeddings use the same local sentence-transformer model from Phase 2. Queries return sourced answers with file and page citations. Integrate with Phase 4's file watcher for incremental re-indexing. Smart context builder decides whether to use RAG, conversation memory, or both.
