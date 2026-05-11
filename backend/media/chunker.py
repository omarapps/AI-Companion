from __future__ import annotations

import re


def count_tokens(text: str) -> int:
    return len(text.split())


def split_into_sentences(text: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+|(?<=[.!?])\n+", text)
    return [s.strip() for s in sentences if s.strip()]


def chunk_document(text: str, max_tokens: int = 3000, overlap: int = 200) -> list[str]:
    sentences = split_into_sentences(text)
    chunks = []
    current_chunk: list[str] = []
    current_tokens = 0

    for sentence in sentences:
        sentence_tokens = count_tokens(sentence)

        if current_tokens + sentence_tokens > max_tokens and current_chunk:
            chunks.append(" ".join(current_chunk))

            overlap_tokens = 0
            overlap_start = 0
            for i in range(len(current_chunk) - 1, -1, -1):
                overlap_tokens += count_tokens(current_chunk[i])
                if overlap_tokens >= overlap:
                    overlap_start = i
                    break

            current_chunk = current_chunk[overlap_start:]
            current_tokens = sum(count_tokens(s) for s in current_chunk)

        current_chunk.append(sentence)
        current_tokens += sentence_tokens

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks
