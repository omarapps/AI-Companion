from __future__ import annotations

from backend.media.parsers import ParsedDocument, ParsingError


class WordParser:
    async def parse(self, file_path: str) -> ParsedDocument:
        try:
            from docx import Document
        except ImportError:
            raise ParsingError("python-docx is not installed")

        try:
            doc = Document(file_path)
        except Exception as e:
            raise ParsingError(f"Cannot open Word document: {e}")

        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        tables = []
        for table in doc.tables:
            rows = []
            for row in table.rows:
                rows.append(" | ".join(cell.text for cell in row.cells))
            tables.append("\n".join(rows))

        full_text = "\n".join(paragraphs)
        if tables:
            full_text += "\n\n[Tables]\n" + "\n\n".join(
                f"Table {i+1}:\n{t}" for i, t in enumerate(tables)
            )

        return ParsedDocument(
            filename=file_path.split("/")[-1].split("\\")[-1],
            full_text=full_text,
            table_count=len(tables),
        )
