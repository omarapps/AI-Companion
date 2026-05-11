from __future__ import annotations

import mimetypes
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from backend.config import AppConfig
from backend.media.audio_processor import preprocess_audio
from backend.media.chunker import chunk_document
from backend.media.image_processor import preprocess_image as process_image
from backend.media.parsers import get_parser, ParsingError
from backend.media.schemas import TranscribeResponse, AnalyzeImageResponse, FileUploadResponse
from backend.media.transcriber import Transcriber
from backend.media.vision import analyze_image, analyze_image_ocr
from backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("/api/media/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(...),
    language: str = Form(default=""),
) -> TranscribeResponse:
    config = AppConfig()

    if not audio.filename:
        raise HTTPException(status_code=400, detail="No audio file provided")

    contents = await audio.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > config.MAX_AUDIO_FILE_SIZE_MB:
        raise HTTPException(status_code=413, detail=f"File too large ({size_mb:.1f}MB > {config.MAX_AUDIO_FILE_SIZE_MB}MB)")

    tmp_dir = Path(config.DATA_DIR) / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(audio.filename).suffix or ".webm"
    tmp_path = str(tmp_dir / f"audio_{uuid.uuid4().hex}{ext}")
    with open(tmp_path, "wb") as f:
        f.write(contents)

    start = time.time()
    try:
        wav_path = await preprocess_audio(tmp_path)
    except Exception:
        wav_path = tmp_path

    transcriber = Transcriber(config)
    try:
        result = await transcriber.transcribe(wav_path, language or None)
    except Exception as e:
        logger.error("transcription_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")
    finally:
        Path(tmp_path).unlink(missing_ok=True)
        if wav_path != tmp_path:
            Path(wav_path).unlink(missing_ok=True)

    elapsed = int((time.time() - start) * 1000)

    return TranscribeResponse(
        text=result.text,
        language=result.language or language or "",
        confidence=0.95,
        duration_seconds=result.duration,
        model_used=config.WHISPER_MODEL,
        processing_time_ms=elapsed,
    )


@router.post("/api/media/analyze-image")
async def analyze_image_endpoint(
    image: UploadFile = File(...),
    prompt: str = Form(default="Describe this image in detail."),
    extract_text: bool = Form(default=False),
) -> AnalyzeImageResponse:
    config = AppConfig()

    if not image.filename:
        raise HTTPException(status_code=400, detail="No image file provided")

    ext = Path(image.filename).suffix.lower()
    allowed = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported image type: {ext}")

    contents = await image.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > config.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(status_code=413, detail=f"File too large ({size_mb:.1f}MB)")

    upload_dir = Path(config.UPLOAD_DIR) / "images"
    upload_dir.mkdir(parents=True, exist_ok=True)

    image_id = f"img_{uuid.uuid4().hex[:12]}"
    ext_safe = ext or ".jpg"
    orig_path = str(upload_dir / f"{image_id}{ext_safe}")
    with open(orig_path, "wb") as f:
        f.write(contents)

    start = time.time()
    try:
        processed = process_image(orig_path, str(upload_dir), max_dim=config.MAX_IMAGE_DIMENSION)

        description = ""
        extracted = None

        if extract_text:
            ocr_prompt = "Extract ALL text from this image. Return the text exactly as written. If Arabic, preserve the Arabic text."
            ocr_result = await analyze_image_ocr(processed["optimized_path"], config=config)
            extracted = ocr_result["description"]

            if prompt and prompt != "Describe this image in detail.":
                desc_result = await analyze_image(processed["optimized_path"], prompt, config)
                description = desc_result["description"]
            else:
                description = extracted
        else:
            result = await analyze_image(processed["optimized_path"], prompt, config)
            description = result["description"]

        elapsed = int((time.time() - start) * 1000)

        return AnalyzeImageResponse(
            description=description,
            extracted_text=extracted,
            image_id=image_id,
            thumbnail_url=f"/api/media/thumbnails/{image_id}_thumb.webp",
            model_used=config.VISION_MODEL,
            processing_time_ms=elapsed,
        )
    except Exception as e:
        logger.error("image_analysis_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Image analysis failed: {str(e)}")
    finally:
        Path(orig_path).unlink(missing_ok=True)


@router.post("/api/media/upload")
async def upload_file(
    file: UploadFile = File(...),
) -> FileUploadResponse:
    config = AppConfig()

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    ext = Path(file.filename).suffix.lower()
    text_types = {".txt", ".md", ".csv", ".json", ".log", ".yaml", ".yml", ".xml", ".html"}
    doc_types = {".pdf", ".docx"}
    allowed = text_types | doc_types
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > config.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(status_code=413, detail=f"File too large ({size_mb:.1f}MB)")

    upload_dir = Path(config.UPLOAD_DIR) / "documents"
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_id = f"file_{uuid.uuid4().hex[:12]}"
    dest = upload_dir / f"{file_id}{ext}"
    with open(dest, "wb") as f:
        f.write(contents)

    mime_type, _ = mimetypes.guess_type(file.filename)
    mime_type = mime_type or "application/octet-stream"

    start = time.time()
    try:
        parser = get_parser(str(dest))
        parsed = await parser.parse(str(dest))

        total_chars = len(parsed.full_text)
        preview = parsed.full_text[:200].replace("\n", " ")
        chunks = len(chunk_document(parsed.full_text)) if total_chars > 4000 else 1

        elapsed = int((time.time() - start) * 1000)

        return FileUploadResponse(
            file_id=file_id,
            filename=file.filename,
            mime_type=mime_type,
            size_bytes=len(contents),
            pages=parsed.total_pages,
            extracted_text_preview=preview,
            total_characters=total_chars,
            chunks=chunks,
            processing_time_ms=elapsed,
        )
    except ParsingError as e:
        logger.error("file_parse_failed", error=str(e))
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error("file_upload_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"File processing failed: {str(e)}")
    finally:
        dest.unlink(missing_ok=True)
