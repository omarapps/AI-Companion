from __future__ import annotations

from pathlib import Path
from typing import Optional


class ParsedDocument:
    def __init__(self, filename: str, full_text: str, total_pages: Optional[int] = None, table_count: int = 0):
        self.filename = filename
        self.full_text = full_text
        self.total_pages = total_pages
        self.table_count = table_count


class ParsingError(Exception):
    pass


def get_parser(file_path: str):
    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        from backend.media.parsers.pdf_parser import PDFParser
        return PDFParser()
    elif ext == ".docx":
        from backend.media.parsers.word_parser import WordParser
        return WordParser()
    else:
        from backend.media.parsers.text_parser import TextParser
        return TextParser()
