from __future__ import annotations

import subprocess
from pathlib import Path


async def preprocess_audio(file_path: str) -> str:
    """Normalize audio to 16kHz mono WAV for optimal Whisper performance."""
    src = Path(file_path)
    output_path = src.with_suffix(".wav")

    subprocess.run(
        [
            "ffmpeg", "-i", str(src),
            "-ar", "16000",
            "-ac", "1",
            "-c:a", "pcm_s16le",
            "-y", str(output_path),
        ],
        check=True, capture_output=True,
    )

    return str(output_path)
