"""
Document chunking module.

Parses documents (PDF, DOCX, PPTX, TXT, MD, CSV) and splits them
using configurable local chunk sizing and overlap.
"""

import os
from typing import List, Dict
import structlog
from src.core.config import get_settings

settings = get_settings()
logger = structlog.get_logger(__name__)


class DocumentChunker:
    """Parse and chunk documents for RAG indexing."""

    def __init__(self):
        self.chunk_size = max(1, settings.rag_chunk_size)
        self.chunk_overlap = min(
            max(0, settings.rag_chunk_overlap),
            self.chunk_size - 1,
        )

    def _split_text(self, text: str) -> List[str]:
        """Split text locally, preferring natural boundaries near chunk ends."""
        text = text.strip()
        if not text:
            return []

        chunks = []
        start = 0
        separators = ("\n\n", "\n", ". ", " ")
        while start < len(text):
            end = min(len(text), start + self.chunk_size)
            if end < len(text):
                search_start = start + (self.chunk_size // 2)
                best_boundary = -1
                for separator in separators:
                    boundary = text.rfind(separator, search_start, end)
                    if boundary >= 0:
                        best_boundary = max(best_boundary, boundary + len(separator))
                if best_boundary > start:
                    end = best_boundary

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            if end >= len(text):
                break
            start = max(start + 1, end - self.chunk_overlap)
        return chunks

    async def chunk_file(self, file_path: str) -> List[Dict]:
        """
        Parse a file and split into chunks with metadata.

        Supports: PDF, DOCX, PPTX, TXT, MD, CSV
        Returns list of dicts with 'text' and 'metadata' keys.
        """
        ext = os.path.splitext(file_path)[1].lower().lstrip(".")
        text = self._extract_text(file_path, ext)

        if not text.strip():
            return []

        chunks = self._split_text(text)

        return [
            {
                "text": chunk,
                "metadata": {
                    "source": os.path.basename(file_path),
                    "file_type": ext,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                },
            }
            for i, chunk in enumerate(chunks)
        ]

    def _extract_text(self, file_path: str, ext: str) -> str:
        """Extract plain text from a document file."""
        extractors = {
            "pdf": self._extract_pdf,
            "docx": self._extract_docx,
            "pptx": self._extract_pptx,
            "txt": self._extract_plaintext,
            "md": self._extract_plaintext,
            "csv": self._extract_csv,
        }
        extractor = extractors.get(ext)
        if not extractor:
            raise ValueError(f"Unsupported file type: {ext}")
        return extractor(file_path)

    def _extract_pdf(self, path: str) -> str:
        """Extract text from PDF using PyPDF2."""
        from PyPDF2 import PdfReader
        reader = PdfReader(path)
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)

    def _extract_docx(self, path: str) -> str:
        """Extract text from DOCX."""
        from docx import Document
        doc = Document(path)
        return "\n\n".join(para.text for para in doc.paragraphs if para.text.strip())

    def _extract_pptx(self, path: str) -> str:
        """Extract text from PPTX."""
        from pptx import Presentation
        prs = Presentation(path)
        texts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    texts.append(shape.text)
        return "\n\n".join(texts)

    def _extract_plaintext(self, path: str) -> str:
        """Extract text from TXT/MD files."""
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    def _extract_csv(self, path: str) -> str:
        """Extract text from CSV files."""
        import csv
        rows = []
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            for row in reader:
                rows.append(" | ".join(row))
        return "\n".join(rows)

    def chunk_text(self, text: str, source: str = "inline") -> List[Dict]:
        """Chunk raw text for indexing (used for transcript chunks)."""
        chunks = self._split_text(text)
        return [
            {
                "text": chunk,
                "metadata": {"source": source, "chunk_index": i, "total_chunks": len(chunks)},
            }
            for i, chunk in enumerate(chunks)
        ]
