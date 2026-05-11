from __future__ import annotations

import json
import time
from typing import AsyncGenerator, Callable


def format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def sse_stream(
    token_generator: AsyncGenerator[str, None],
    model: str,
    provider: str,
) -> AsyncGenerator[str, None]:
    yield format_sse("metadata", {"model": model, "provider": provider})

    start = time.time()
    idx = 0

    async for token in token_generator:
        yield format_sse("token", {"content": token, "index": idx})
        idx += 1

    elapsed = time.time() - start

    yield format_sse("done", {
        "total_tokens": {"input": 0, "output": idx},
        "duration_ms": round(elapsed * 1000),
        "model": model,
    })
