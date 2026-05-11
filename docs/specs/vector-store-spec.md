# Vector Store Specification — Phase 2

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08

---

## 1. Purpose

The vector store provides **semantic memory** — the ability to recall past conversations and facts based on meaning similarity rather than exact keyword matching. When the user asks about "my programming projects", the system retrieves past discussions about coding even if the exact words differ.

---

## 2. Technology Choice: ChromaDB

| Factor | ChromaDB | Alternatives Considered |
|---|---|---|
| Deployment | Embedded (no server) | Qdrant (needs server), FAISS (no persistence API) |
| Persistence | Built-in file-based | FAISS needs manual save/load |
| Python Native | Yes | Qdrant has Python client but needs gRPC |
| Metadata Filtering | Full support | FAISS: none, Qdrant: full |
| Local-First | Perfect fit | Pinecone: cloud only |
| Performance | Good for < 1M vectors | FAISS faster at scale |

---

## 3. Collections Architecture

```
ChromaDB Instance (persistent storage at data/chromadb/)
│
├── Collection: "conversation_memories"
│   │  Stores: Important message pairs and conversation summaries
│   │  Embedding: sentence-transformers/all-MiniLM-L6-v2
│   │
│   └── Document Schema:
│       ├── id: "mem_{uuid}"
│       ├── document: "User asked about X, AI explained Y..."
│       ├── embedding: [0.12, -0.34, ...] (384 dimensions)
│       └── metadata:
│           ├── conversation_id: "conv_abc"
│           ├── message_ids: ["msg_1", "msg_2"]
│           ├── timestamp: "2026-05-08T23:00:00Z"
│           ├── importance: 0.85
│           ├── topic: "programming"
│           └── user_id: "default_user"
│
├── Collection: "user_knowledge"
│   │  Stores: Extracted facts and preferences as searchable vectors
│   │
│   └── Document Schema:
│       ├── id: "know_{uuid}"
│       ├── document: "User's name is Ahmed, works as a software engineer"
│       ├── embedding: [...]
│       └── metadata:
│           ├── fact_ids: ["fact_001", "fact_002"]
│           ├── category: "personal"
│           ├── timestamp: "2026-05-01T10:00:00Z"
│           └── user_id: "default_user"
│
└── Collection: "task_context"  (future: Phase 4+)
    │  Stores: Task descriptions for semantic task matching
    └── ...
```

---

## 4. Embedding Pipeline

### 4.1 What Gets Embedded

| Content Type | Trigger | Importance Score |
|---|---|---|
| User's substantive messages (> 20 chars) | After each message | 0.5 (base) |
| User + Assistant pairs on important topics | After extraction | 0.7–0.9 (topic-based) |
| Extracted facts (concatenated per category) | After fact extraction | 0.8 |
| Conversation summaries | Every 20 messages | 0.6 |
| Explicit "remember this" content | User command | 1.0 |

**Not Embedded:**
- Greetings ("مرحباً", "أهلاً")
- Very short messages (< 20 characters)
- System messages
- Error messages

### 4.2 Importance Scoring

```python
def calculate_importance(message: str, extraction_result: ExtractionResult) -> float:
    """Score 0.0–1.0 for how important a message is to remember."""
    score = 0.3  # Base score
    
    # Length factor: longer messages tend to be more substantive
    if len(message) > 100: score += 0.1
    if len(message) > 300: score += 0.1
    
    # Facts extracted → high importance
    if extraction_result.facts: score += 0.2
    
    # Tasks or events → high importance
    if extraction_result.tasks or extraction_result.events: score += 0.2
    
    # Explicit memory command → maximum importance
    if is_memory_command(message): score = 1.0
    
    # Question about the user → important context
    if contains_personal_info(message): score += 0.15
    
    return min(score, 1.0)
```

### 4.3 Embedding Model

```python
from sentence_transformers import SentenceTransformer

# Model: all-MiniLM-L6-v2
# - Size: 90 MB
# - Dimensions: 384
# - Speed: ~14,000 sentences/sec on GPU, ~100 on CPU
# - Languages: Multilingual (including Arabic)
# - Quality: Good balance of speed and accuracy

model = SentenceTransformer("all-MiniLM-L6-v2")

# For better Arabic support (alternative):
# model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
# - Size: 470 MB
# - Dimensions: 384
# - Better Arabic quality but larger
```

### 4.4 Chunking Strategy

For long messages or conversation summaries:

```python
def chunk_for_embedding(text: str, max_length: int = 500) -> list[str]:
    """Split long text into overlapping chunks for embedding."""
    if len(text) <= max_length:
        return [text]
    
    chunks = []
    sentences = split_into_sentences(text)
    current_chunk = ""
    
    for sentence in sentences:
        if len(current_chunk) + len(sentence) > max_length:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = sentence
        else:
            current_chunk += " " + sentence
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks
```

---

## 5. Retrieval Strategy

### 5.1 Query Flow

```
User message arrives
    │
    ├──► Embed the user message
    │
    ├──► Query "conversation_memories" collection
    │    ├── Top 5 by similarity (threshold > 0.65)
    │    └── Filter: user_id, recency boost
    │
    ├──► Query "user_knowledge" collection
    │    ├── Top 3 by similarity (threshold > 0.60)
    │    └── Filter: user_id, is_active
    │
    ├──► Merge and rank results
    │    ├── Score = similarity × importance × recency_decay
    │    └── Deduplicate overlapping content
    │
    └──► Return top N memories for prompt injection
```

### 5.2 Recency Decay

Recent memories are more relevant than old ones:

```python
import math
from datetime import datetime, timedelta

def recency_score(memory_timestamp: datetime, half_life_days: int = 30) -> float:
    """
    Exponential decay: recent memories score higher.
    Half-life of 30 days means a 30-day-old memory scores 0.5.
    """
    age_days = (datetime.utcnow() - memory_timestamp).total_seconds() / 86400
    return math.exp(-0.693 * age_days / half_life_days)

# Examples:
# Today: 1.0
# 1 week ago: 0.85
# 1 month ago: 0.50
# 3 months ago: 0.12
# 6 months ago: 0.015
```

### 5.3 Combined Ranking

```python
def rank_memories(results: list[SearchResult]) -> list[SearchResult]:
    for result in results:
        result.final_score = (
            result.similarity_score * 0.5 +    # Semantic relevance
            result.importance * 0.3 +           # How important this memory was
            recency_score(result.timestamp) * 0.2  # How recent
        )
    
    return sorted(results, key=lambda r: r.final_score, reverse=True)
```

---

## 6. Conversation Summarization

Every 20 messages, generate a summary to:
1. Reduce vector store growth
2. Provide high-level context

```python
SUMMARIZATION_PROMPT = """
Summarize the following conversation segment in 2-3 sentences.
Focus on: key topics discussed, decisions made, facts learned about the user,
and any action items or commitments.
Respond in the same language as the conversation.

Conversation:
{messages}
"""
```

The summary is embedded and stored with metadata linking to the original message range.

---

## 7. Configuration

```bash
# .env additions for Phase 2
EMBEDDING_MODEL=all-MiniLM-L6-v2
CHROMADB_PATH=./data/chromadb
MEMORY_SEARCH_TOP_K=10
MEMORY_SIMILARITY_THRESHOLD=0.65
MEMORY_RECENCY_HALF_LIFE_DAYS=30
SUMMARIZE_EVERY_N_MESSAGES=20
```

---

## 8. Graceful Degradation

If ChromaDB is unavailable:
1. Log a WARNING
2. Skip vector operations (embedding + search)
3. Fall back to SQLite-only memory (recent messages + structured facts)
4. Retry ChromaDB connection every 60 seconds
5. When ChromaDB recovers, backfill any missed embeddings
