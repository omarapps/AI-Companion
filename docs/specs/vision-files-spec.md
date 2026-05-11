# Vision & File Processing Specification — Phase 3

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08

---

## 1. Vision Processing Pipeline

```
Image arrives (upload or paste)
    │
    ├──► Validate: type, size, dimensions
    │
    ├──► Pre-process:
    │    ├── Resize if > 4096px on any side
    │    ├── Generate thumbnail (200×200) for chat UI
    │    ├── Convert to supported format (JPEG/PNG/WebP)
    │    └── Save original to data/uploads/images/
    │
    ├──► Route to Vision model:
    │    ├── GPT-4o (primary — supports image+text)
    │    ├── Gemini Pro Vision (fallback)
    │    └── Claude (if supports vision)
    │
    └──► Return: description + OCR text + original image ref
```

### 1.1 Vision API Endpoint

```
POST /api/media/analyze-image
Content-Type: multipart/form-data
```

**Request:**
```
image: <binary file>
prompt: "ما محتوى هذه الصورة؟"   (optional, default: "Describe this image")
extract_text: true                (optional, OCR mode)
model: "gpt-4o"                   (optional)
```

**Response** `200 OK`:
```json
{
  "description": "صورة لشاشة حاسوب تعرض كود Python في محرر VS Code",
  "extracted_text": "def hello():\n    print('Hello World')",
  "image_id": "img_abc123",
  "thumbnail_url": "/api/media/thumbnails/img_abc123.webp",
  "model_used": "gpt-4o",
  "processing_time_ms": 3200
}
```

### 1.2 Vision Model Integration

```python
async def analyze_image(
    image_path: str,
    prompt: str,
    model: str = "gpt-4o"
) -> VisionResult:
    """Send image to a vision-capable model."""
    
    # Encode image to base64
    base64_image = encode_image_to_base64(image_path)
    
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{base64_image}",
                        "detail": "high"  # or "low" for faster/cheaper
                    }
                }
            ]
        }
    ]
    
    response = await llm_router.complete(messages=messages, model=model)
    
    return VisionResult(
        description=response.content,
        model_used=model,
    )
```

### 1.3 Image Pre-processing

```python
from PIL import Image

def preprocess_image(file_path: str) -> ProcessedImage:
    """Resize, optimize, and generate thumbnail."""
    img = Image.open(file_path)
    
    # Resize if too large (Vision APIs have limits)
    max_dim = 4096
    if max(img.size) > max_dim:
        ratio = max_dim / max(img.size)
        new_size = (int(img.width * ratio), int(img.height * ratio))
        img = img.resize(new_size, Image.LANCZOS)
    
    # Save optimized version
    optimized_path = save_optimized(img, quality=85)
    
    # Generate thumbnail for chat UI
    thumb = img.copy()
    thumb.thumbnail((200, 200))
    thumbnail_path = save_thumbnail(thumb)
    
    return ProcessedImage(
        original_path=file_path,
        optimized_path=optimized_path,
        thumbnail_path=thumbnail_path,
        width=img.width,
        height=img.height,
        size_bytes=os.path.getsize(optimized_path),
    )
```

---

## 2. File Processing Pipeline

```
File arrives (upload or drag & drop)
    │
    ├──► Validate: extension, size, MIME type
    │
    ├──► Route to parser by type:
    │    ├── .txt/.md/.csv/.json → TextParser
    │    ├── .pdf → PDFParser
    │    └── .docx → WordParser
    │
    ├──► Extract text content
    │
    ├──► Chunk if large (> 4000 tokens)
    │    └── Split into overlapping chunks
    │
    ├──► Save metadata to DB
    │
    └──► Inject into chat context
```

### 2.1 File Upload API

```
POST /api/media/upload
Content-Type: multipart/form-data
```

**Request:**
```
file: <binary file>
```

**Response** `200 OK`:
```json
{
  "file_id": "file_xyz789",
  "filename": "report.pdf",
  "mime_type": "application/pdf",
  "size_bytes": 1245678,
  "pages": 15,
  "extracted_text_preview": "ملخص التقرير السنوي لعام 2025...",
  "total_characters": 45000,
  "chunks": 8,
  "processing_time_ms": 2100
}
```

### 2.2 Parser Implementations

#### PDF Parser

```python
import fitz  # PyMuPDF

class PDFParser:
    MAX_PAGES = 100
    
    async def parse(self, file_path: str) -> ParsedDocument:
        doc = fitz.open(file_path)
        
        if doc.page_count > self.MAX_PAGES:
            raise FileTooLargeError(
                f"PDF has {doc.page_count} pages (max: {self.MAX_PAGES})"
            )
        
        pages = []
        for page_num, page in enumerate(doc):
            text = page.get_text("text")
            
            # Extract images from page (for vision analysis if needed)
            images = []
            for img_info in page.get_images():
                xref = img_info[0]
                base_image = doc.extract_image(xref)
                images.append(base_image)
            
            pages.append(PageContent(
                page_number=page_num + 1,
                text=text,
                image_count=len(images),
            ))
        
        doc.close()
        
        return ParsedDocument(
            filename=Path(file_path).name,
            total_pages=len(pages),
            pages=pages,
            full_text="\n\n".join(p.text for p in pages),
        )
```

#### Word Parser

```python
from docx import Document

class WordParser:
    async def parse(self, file_path: str) -> ParsedDocument:
        doc = Document(file_path)
        
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)
        
        # Extract tables
        tables = []
        for table in doc.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text for cell in row.cells]
                table_data.append(row_data)
            tables.append(table_data)
        
        full_text = "\n".join(paragraphs)
        if tables:
            full_text += "\n\n[Tables]\n"
            for i, table in enumerate(tables):
                full_text += f"\nTable {i+1}:\n"
                for row in table:
                    full_text += " | ".join(row) + "\n"
        
        return ParsedDocument(
            filename=Path(file_path).name,
            total_pages=None,
            full_text=full_text,
            table_count=len(tables),
        )
```

#### Text Parser

```python
class TextParser:
    SUPPORTED = {'.txt', '.md', '.csv', '.json', '.log', '.yaml', '.yml'}
    
    async def parse(self, file_path: str) -> ParsedDocument:
        encoding = detect_encoding(file_path)
        
        with open(file_path, 'r', encoding=encoding) as f:
            content = f.read()
        
        return ParsedDocument(
            filename=Path(file_path).name,
            full_text=content,
        )
```

### 2.3 Smart Chunking

```python
def chunk_document(text: str, max_tokens: int = 3000, overlap: int = 200) -> list[str]:
    """Split document into overlapping chunks for LLM context."""
    sentences = split_into_sentences(text)
    chunks = []
    current_chunk = []
    current_tokens = 0
    
    for sentence in sentences:
        sentence_tokens = count_tokens(sentence)
        
        if current_tokens + sentence_tokens > max_tokens and current_chunk:
            # Save current chunk
            chunks.append(" ".join(current_chunk))
            
            # Keep overlap sentences for context continuity
            overlap_tokens = 0
            overlap_start = len(current_chunk)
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
```

### 2.4 Document Context Injection

For short documents (< context budget): inject full text.
For long documents: inject relevant chunks based on user's question.

```python
async def inject_document_context(
    document: ParsedDocument,
    user_question: str,
    max_tokens: int = 8000
) -> str:
    """Select the most relevant document content for the user's question."""
    
    if count_tokens(document.full_text) <= max_tokens:
        return f"[Document: {document.filename}]\n{document.full_text}"
    
    # Chunk and find most relevant chunks via embedding similarity
    chunks = chunk_document(document.full_text)
    question_embedding = await embed(user_question)
    
    scored_chunks = []
    for chunk in chunks:
        chunk_embedding = await embed(chunk)
        similarity = cosine_similarity(question_embedding, chunk_embedding)
        scored_chunks.append((chunk, similarity))
    
    # Take top chunks that fit in budget
    scored_chunks.sort(key=lambda x: x[1], reverse=True)
    
    selected = []
    remaining_tokens = max_tokens
    for chunk, score in scored_chunks:
        chunk_tokens = count_tokens(chunk)
        if chunk_tokens <= remaining_tokens:
            selected.append(chunk)
            remaining_tokens -= chunk_tokens
    
    context = "\n\n---\n\n".join(selected)
    return f"[Document: {document.filename} — relevant excerpts]\n{context}"
```

---

## 3. Attachment Data Model

### Backend

```python
class Attachment(BaseModel):
    id: str = Field(default_factory=generate_id)
    type: Literal["image", "audio", "document"]
    filename: str
    mime_type: str
    size_bytes: int
    storage_path: str           # Server file path
    thumbnail_path: Optional[str] = None
    extracted_text: Optional[str] = None
    metadata: Optional[dict] = None  # Pages, dimensions, duration, etc.
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

### Frontend (TypeScript)

```typescript
interface Attachment {
  id: string;
  type: 'image' | 'audio' | 'document';
  filename: string;
  mimeType: string;
  sizeBytes: number;
  thumbnailUrl?: string;
  extractedText?: string;
  metadata?: {
    pages?: number;
    width?: number;
    height?: number;
    duration?: number;
  };
  // Frontend-only state
  uploadProgress?: number;      // 0-100
  status: 'uploading' | 'processing' | 'ready' | 'error';
  errorMessage?: string;
  localPreviewUrl?: string;     // Object URL for preview before upload
}
```

---

## 4. Updated Chat Request Schema

```json
{
  "message": "لخص لي هذا المستند",
  "conversation_id": "conv_main",
  "model": "gpt-4o",
  "attachments": [
    {
      "file_id": "file_xyz789",
      "type": "document"
    }
  ],
  "audio_transcript": null,
  "options": {
    "stream": true,
    "include_memory": true
  }
}
```

---

## 5. File Cleanup Policy

```python
async def cleanup_old_uploads():
    """Run daily to clean up old uploaded files."""
    cutoff = datetime.utcnow() - timedelta(days=30)
    
    # Keep audio for only 7 days (privacy)
    audio_cutoff = datetime.utcnow() - timedelta(days=7)
    
    for file in scan_directory("data/uploads"):
        if file.is_audio and file.created_at < audio_cutoff:
            file.delete()
        elif file.created_at < cutoff:
            file.delete()
```

---

## 6. Configuration

```bash
# .env additions for Phase 3
MAX_UPLOAD_SIZE_MB=50
MAX_AUDIO_DURATION_SECONDS=300
MAX_IMAGE_DIMENSION=4096
MAX_PDF_PAGES=100
UPLOAD_DIR=./data/uploads
UPLOAD_RETENTION_DAYS=30
AUDIO_RETENTION_DAYS=7
VISION_MODEL=gpt-4o
VISION_DETAIL=high            # "high" or "low"
```

---

## 7. Extended File Parsers (GAP-5 Fix)

> **README Reference:** Lines 117–126 — Excel support, table extraction, file comparison, organization

### 7.1 Excel Parser

```python
import openpyxl

class ExcelParser:
    MAX_ROWS = 10000
    MAX_SHEETS = 20
    
    async def parse(self, file_path: str) -> ParsedDocument:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        
        sheets_content = []
        for sheet_name in wb.sheetnames[:self.MAX_SHEETS]:
            ws = wb[sheet_name]
            rows = []
            for i, row in enumerate(ws.iter_rows(values_only=True)):
                if i >= self.MAX_ROWS:
                    break
                rows.append([str(cell) if cell is not None else "" for cell in row])
            
            # Format as markdown table
            if rows:
                header = rows[0]
                data_rows = rows[1:]
                table_md = "| " + " | ".join(header) + " |\n"
                table_md += "|" + "|".join(["---"] * len(header)) + "|\n"
                for row in data_rows:
                    table_md += "| " + " | ".join(row) + " |\n"
                sheets_content.append(f"### Sheet: {sheet_name}\n\n{table_md}")
        
        wb.close()
        full_text = "\n\n".join(sheets_content)
        
        return ParsedDocument(
            filename=Path(file_path).name,
            full_text=full_text,
            table_count=len(sheets_content),
        )
```

### 7.2 Table Extraction Service

```python
class TableExtractor:
    """Extract structured tables from any document type."""
    
    async def extract_tables(self, file_path: str) -> list[ExtractedTable]:
        ext = Path(file_path).suffix.lower()
        
        if ext == ".xlsx":
            return await self._from_excel(file_path)
        elif ext == ".docx":
            return await self._from_word(file_path)
        elif ext == ".pdf":
            return await self._from_pdf_with_llm(file_path)
        elif ext == ".csv":
            return await self._from_csv(file_path)
        else:
            return []
    
    async def _from_pdf_with_llm(self, file_path: str) -> list[ExtractedTable]:
        """Use LLM to extract tables from PDF text."""
        parser = PDFParser()
        doc = await parser.parse(file_path)
        
        result = await llm_router.complete(messages=[{
            "role": "user",
            "content": f"""Extract all tables from this document text.
Return JSON: [{{"title": "...", "headers": [...], "rows": [[...], ...]}}]

Document:
{doc.full_text[:8000]}"""
        }])
        return [ExtractedTable(**t) for t in json.loads(result.content)]

class ExtractedTable(BaseModel):
    title: Optional[str] = None
    headers: list[str]
    rows: list[list[str]]
    source_page: Optional[int] = None
```

---

## 8. Advanced File Operations (GAP-5 Fix)

### 8.1 File Comparison

```python
class FileComparator:
    async def compare(self, file_paths: list[str], user_question: str = None) -> ComparisonResult:
        """Compare 2+ files and highlight differences/similarities."""
        parsed_docs = []
        for path in file_paths:
            parser = self._get_parser(path)
            doc = await parser.parse(path)
            parsed_docs.append({"filename": doc.filename, "content": doc.full_text[:4000]})
        
        prompt = f"""
Compare these {len(parsed_docs)} documents and provide:
1. Key similarities
2. Key differences
3. Summary table of comparison points
{f'Focus on: {user_question}' if user_question else ''}

Documents:
{json.dumps(parsed_docs, ensure_ascii=False)}

Return in the user's language (Arabic preferred).
"""
        result = await llm_router.complete(messages=[{"role": "user", "content": prompt}])
        return ComparisonResult(summary=result.content, file_count=len(file_paths))
```

### 8.2 File Organization Suggestions

```python
class FileOrganizer:
    async def suggest_organization(self, folder_path: str, user_id: str) -> list[OrganizationSuggestion]:
        """Analyze files in a folder and suggest organization."""
        files = []
        for path in Path(folder_path).iterdir():
            if path.is_file():
                files.append({
                    "name": path.name,
                    "ext": path.suffix,
                    "size": path.stat().st_size,
                    "modified": datetime.fromtimestamp(path.stat().st_mtime).isoformat(),
                })
        
        prompt = f"""
Analyze these files and suggest a better organization structure.
Current files: {json.dumps(files, ensure_ascii=False)}

Suggest: folder categories, naming conventions, and which files should move where.
Return JSON: [{{"file": "...", "suggested_folder": "...", "reason": "..."}}]
"""
        result = await llm_router.complete(messages=[{"role": "user", "content": prompt}])
        return [OrganizationSuggestion(**s) for s in json.loads(result.content)]

class OrganizationSuggestion(BaseModel):
    file: str
    suggested_folder: str
    reason: str
```

### 8.3 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/files/extract-tables` | Extract tables from any document |
| POST | `/api/files/compare` | Compare multiple files |
| POST | `/api/files/organize` | Suggest folder organization |

### 8.4 Updated Supported Formats

| Format | Parser | Status |
|---|---|---|
| `.txt`, `.md`, `.csv`, `.json` | TextParser | ✅ Phase 3 |
| `.pdf` | PDFParser (PyMuPDF) | ✅ Phase 3 |
| `.docx` | WordParser (python-docx) | ✅ Phase 3 |
| `.xlsx` | ExcelParser (openpyxl) | ✅ **NEW — GAP-5 Fix** |

### 8.5 Additional Dependencies

```
openpyxl        # Excel file support
```
