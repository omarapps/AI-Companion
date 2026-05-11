from __future__ import annotations

from pathlib import Path

from backend.media.parsers import ParsedDocument, ParsingError

SUPPORTED = {".txt", ".md", ".csv", ".json", ".log", ".yaml", ".yml", ".xml", ".html"}


class TextParser:
    async def parse(self, file_path: str) -> ParsedDocument:
        ext = Path(file_path).suffix.lower()
        if ext not in SUPPORTED:
            raise ParsingError(f"Unsupported text format: {ext}")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            try:
                with open(file_path, "r", encoding="cp1256") as f:
                    content = f.read()
            except Exception as e:
                raise ParsingError(f"Cannot read file: {e}")
        except Exception as e:
            raise ParsingError(f"Cannot read file: {e}")

        return ParsedDocument(
            filename=file_path.split("/")[-1].split("\\")[-1],
            full_text=content,
        )
