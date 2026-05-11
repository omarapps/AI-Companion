from __future__ import annotations

from backend.media.parsers import ParsedDocument, ParsingError
from backend.utils.logger import get_logger

logger = get_logger(__name__)

MAX_PAGES = 100


class PDFParser:
    async def parse(self, file_path: str) -> ParsedDocument:
        import fitz

        try:
            doc = fitz.open(file_path)
        except Exception as e:
            raise ParsingError(f"Cannot open PDF: {e}")

        if doc.page_count > MAX_PAGES:
            doc.close()
            raise ParsingError(f"PDF has {doc.page_count} pages (max: {MAX_PAGES})")

        pages_text = []
        for page_num in range(doc.page_count):
            page = doc[page_num]
            text = page.get_text("text")
            pages_text.append(text)

        doc.close()

        full_text = "\n\n".join(pages_text)
        return ParsedDocument(
            filename=file_path.split("/")[-1].split("\\")[-1],
            full_text=full_text,
            total_pages=len(pages_text),
        )
