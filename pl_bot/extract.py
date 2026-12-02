from __future__ import annotations

import io
import re
from pathlib import Path
from typing import BinaryIO, Iterable, Union

import pdfplumber

PathLike = Union[str, Path, BinaryIO, bytes]


def _open_pdf(source: PathLike):
    if isinstance(source, (str, Path)):
        return pdfplumber.open(str(source))
    if isinstance(source, bytes):
        return pdfplumber.open(io.BytesIO(source))
    # file-like
    data = source.read()
    if isinstance(data, str):
        data = data.encode("utf-8")
    return pdfplumber.open(io.BytesIO(data))


def extract_text_from_pdf(source: PathLike, *, max_pages: int | None = None) -> str:
    """Extract plain text from a PDF path, bytes, or file-like object."""
    parts: list[str] = []
    with _open_pdf(source) as pdf:
        pages = pdf.pages if max_pages is None else pdf.pages[:max_pages]
        for page in pages:
            text = page.extract_text() or ""
            if text.strip():
                parts.append(text.strip())
    return "\n\n".join(parts)


def chunk_text(text: str, chunk_size: int = 8000, overlap: int = 400) -> list[str]:
    """Split long PDF text into overlapping chunks for LLM context windows."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return chunks


_METRIC_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Revenue", re.compile(r"(?i)\b(?:total\s+)?(?:net\s+)?revenue\b[^\d\-]*([-+]?\(?\$?[\d,]+(?:\.\d+)?\)?)")),
    ("Gross Profit", re.compile(r"(?i)\bgross\s+profit\b[^\d\-]*([-+]?\(?\$?[\d,]+(?:\.\d+)?\)?)")),
    ("Operating Income", re.compile(r"(?i)\boperating\s+(?:income|profit)\b[^\d\-]*([-+]?\(?\$?[\d,]+(?:\.\d+)?\)?)")),
    ("Net Profit", re.compile(r"(?i)\bnet\s+(?:income|profit|earnings)\b[^\d\-]*([-+]?\(?\$?[\d,]+(?:\.\d+)?\)?)")),
    ("Expenses", re.compile(r"(?i)\b(?:total\s+)?(?:operating\s+)?expenses?\b[^\d\-]*([-+]?\(?\$?[\d,]+(?:\.\d+)?\)?)")),
)


def extract_metrics_heuristic(text: str) -> dict[str, str]:
    """Best-effort P&L metric scrape when no LLM key is configured."""
    found: dict[str, str] = {}
    for label, pattern in _METRIC_PATTERNS:
        match = pattern.search(text)
        if match:
            found[label] = match.group(1).strip()
    return found


def merge_texts(chunks: Iterable[str]) -> str:
    return "\n\n".join(c.strip() for c in chunks if c and c.strip())
