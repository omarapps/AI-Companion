from __future__ import annotations

import os
from pathlib import Path

from PIL import Image


def preprocess_image(file_path: str, output_dir: str, max_dim: int = 4096) -> dict:
    img = Image.open(file_path)

    if img.mode == "RGBA":
        background = Image.new("RGB", img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])
        img = background
    elif img.mode != "RGB":
        img = img.convert("RGB")

    if max(img.size) > max_dim:
        ratio = max_dim / max(img.size)
        new_size = (int(img.width * ratio), int(img.height * ratio))
        img = img.resize(new_size, Image.LANCZOS)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    stem = Path(file_path).stem
    optimized_path = str(out_dir / f"{stem}_optimized.jpg")
    img.save(optimized_path, "JPEG", quality=85)

    thumb = img.copy()
    thumb.thumbnail((200, 200))
    thumbnail_path = str(out_dir / f"{stem}_thumb.webp")
    thumb.save(thumbnail_path, "WEBP", quality=70)

    return {
        "optimized_path": optimized_path,
        "thumbnail_path": thumbnail_path,
        "width": img.width,
        "height": img.height,
        "size_bytes": os.path.getsize(optimized_path),
    }
