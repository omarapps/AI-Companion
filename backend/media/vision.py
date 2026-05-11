from __future__ import annotations

import base64
from pathlib import Path

from litellm import acompletion

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)


async def analyze_image(image_path: str, prompt: str = "Describe this image", config: AppConfig = None) -> dict:
    if config is None:
        config = AppConfig()

    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")

    mime = _detect_mime(image_path)

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{mime};base64,{b64}",
                        "detail": config.VISION_DETAIL,
                    },
                },
            ],
        }
    ]

    model = config.VISION_MODEL
    is_gemini = model.startswith("gemini")
    prefix = "gemini" if is_gemini else "openai"
    api_key = config.GOOGLE_API_KEY if is_gemini else config.OPENAI_API_KEY
    response = await acompletion(
        model=f"{prefix}/{model}",
        messages=messages,
        api_key=api_key,
        temperature=0.1,
        max_tokens=2000,
    )

    content = response.choices[0].message.content or ""
    return {"description": content, "model_used": model}


async def analyze_image_ocr(image_path: str, prompt: str = "Extract all text from this image", config: AppConfig = None) -> dict:
    return await analyze_image(image_path, prompt, config)


def _detect_mime(path: str) -> str:
    ext = Path(path).suffix.lower()
    return {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
        ".bmp": "image/bmp",
    }.get(ext, "image/jpeg")
