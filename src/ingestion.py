from __future__ import annotations

import argparse
import hashlib
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from src.config import get_settings
from src.vector_store import HandbookStore

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DocumentChunk:
    id: str
    text: str
    source: str
    page: int | None = None
    url: str | None = None


def extract_pages(pdf_path: Path) -> list[tuple[int, str]]:
    if not pdf_path.is_file():
        raise FileNotFoundError("Handbook PDF not found: {}".format(pdf_path))
    reader = PdfReader(str(pdf_path))
    pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = _normalize_extracted_text(page.extract_text() or "")
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if text:
            pages.append((page_number, text))
    if not pages:
        raise ValueError("No extractable text found in the handbook PDF.")
    return pages


def _normalize_extracted_text(text: str) -> str:
    character_gap = r"(?<=[A-Za-z]) (?=[A-Za-z])|(?<=\d) (?=\d)"
    single_character_gaps = len(re.findall(character_gap, text))
    spaces = text.count(" ")
    if spaces and single_character_gaps / spaces > 0.3:
        text = re.sub(character_gap, "", text)
    return re.sub(r"[ \t]+\n", "\n", text)


def chunk_pages(
    pages: list[tuple[int, str]],
    source: str,
    chunk_size: int = 1200,
    overlap: int = 150,
) -> list[DocumentChunk]:
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Require chunk_size > overlap >= 0.")

    chunks = []
    for page_number, text in pages:
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
        blocks = []
        current = ""
        for paragraph in paragraphs or [text.strip()]:
            if len(paragraph) > chunk_size:
                if current:
                    blocks.append(current)
                    current = ""
                start = 0
                while start < len(paragraph):
                    end = min(start + chunk_size, len(paragraph))
                    blocks.append(paragraph[start:end].strip())
                    if end == len(paragraph):
                        break
                    start = end - overlap
                continue
            candidate = "{}\n\n{}".format(current, paragraph).strip()
            if current and len(candidate) > chunk_size:
                blocks.append(current)
                current = paragraph
            else:
                current = candidate
        if current:
            blocks.append(current)

        for index, block in enumerate(blocks):
            digest = hashlib.sha256(
                "{}:{}:{}:{}".format(source, page_number, index, block).encode("utf-8")
            ).hexdigest()
            chunks.append(
                DocumentChunk(
                    id=digest,
                    text=block,
                    source=source,
                    page=page_number,
                )
            )
    return chunks


def ingest_pdf(pdf_path: Path, store: HandbookStore, chunk_size: int, overlap: int) -> int:
    pages = extract_pages(pdf_path)
    chunks = chunk_pages(pages, "Student Handbook", chunk_size, overlap)
    store.delete_source("Student Handbook")
    store.delete_source(pdf_path.name)
    store.delete_source("handbook.pdf")
    store.upsert(chunks)
    logger.info("Indexed %d chunks from %s", len(chunks), pdf_path)
    return len(chunks)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description="Index the handbook and ZAIO knowledge sources.")
    parser.add_argument("--pdf", type=Path, help="PDF path (defaults to HANDBOOK_PATH).")
    parser.add_argument("--skip-pdf", action="store_true", help="Do not index the handbook.")
    parser.add_argument("--skip-website", action="store_true", help="Do not crawl ZAIO.")
    parser.add_argument("--website", help="ZAIO start URL (defaults to WEBSITE_URL).")
    parser.add_argument("--max-pages", type=int, help="Maximum ZAIO pages to crawl.")
    args = parser.parse_args()
    settings = get_settings()
    store = HandbookStore.from_settings(settings)
    total = 0
    if not args.skip_pdf:
        pdf_path = args.pdf or settings.handbook_path
        total += ingest_pdf(pdf_path, store, settings.chunk_size, settings.chunk_overlap)
    if not args.skip_website:
        from src.website_ingestion import ingest_website

        total += ingest_website(
            store=store,
            start_url=args.website or settings.website_url,
            max_pages=args.max_pages or settings.website_max_pages,
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap,
        )
    print("Indexed {} knowledge-base chunks.".format(total))


if __name__ == "__main__":
    main()
