import hashlib
import logging
import re
from collections import deque
from dataclasses import dataclass
from urllib.parse import urldefrag, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from src.ingestion import DocumentChunk

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WebPage:
    url: str
    text: str


def clean_page_html(html: str, url: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "nav", "header", "footer", "aside"]):
        tag.decompose()

    main = soup.find("main") or soup.find("article")
    root = main or soup.find("body") or soup
    text = "\n".join(line.strip() for line in root.get_text("\n").splitlines())
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def crawl_website(
    start_url: str,
    max_pages: int = 30,
    timeout: float = 30.0,
) -> list[WebPage]:
    start_url = urldefrag(start_url)[0].rstrip("/") + "/"
    allowed_host = urlparse(start_url).netloc.lower()
    queue = deque([start_url])
    visited = set()
    pages = []

    while queue and len(pages) < max_pages:
        url = queue.popleft()
        if url in visited:
            continue
        visited.add(url)
        try:
            response = requests.get(
                url,
                timeout=timeout,
                headers={"User-Agent": "Mozilla/5.0 (compatible; RAGAssistant/2.0)"},
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.warning("Could not crawl %s: %s", url, exc)
            continue

        content_type = response.headers.get("content-type", "")
        if "html" not in content_type.lower():
            continue

        text = clean_page_html(response.text, url)
        if text:
            pages.append(WebPage(url=url, text=text))

        soup = BeautifulSoup(response.text, "html.parser")
        for anchor in soup.find_all("a", href=True):
            candidate = urldefrag(urljoin(url, anchor["href"]))[0]
            parsed = urlparse(candidate)
            if parsed.scheme not in {"http", "https"}:
                continue
            if parsed.netloc.lower() != allowed_host:
                continue
            candidate = candidate.rstrip("/") + "/"
            if candidate not in visited:
                queue.append(candidate)

    logger.info("Crawled %d ZAIO pages", len(pages))
    return pages


def chunk_web_pages(
    pages: list[WebPage],
    chunk_size: int = 1200,
    overlap: int = 150,
) -> list[DocumentChunk]:
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Require chunk_size > overlap >= 0.")

    chunks = []
    for page in pages:
        paragraphs = [part.strip() for part in re.split(r"\n{2,}", page.text) if part.strip()]
        blocks = []
        current = ""
        for paragraph in paragraphs:
            candidate = "{}\n\n{}".format(current, paragraph).strip()
            if current and len(candidate) > chunk_size:
                blocks.append(current)
                current = paragraph
            elif len(paragraph) > chunk_size:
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
            else:
                current = candidate
        if current:
            blocks.append(current)

        for index, block in enumerate(blocks):
            digest = hashlib.sha256(
                "{}:{}:{}:{}".format("Website", page.url, index, block).encode("utf-8")
            ).hexdigest()
            chunks.append(
                DocumentChunk(
                    id=digest,
                    text=block,
                    source="Website",
                    page=None,
                    url=page.url,
                )
            )
    return chunks


def ingest_website(
    store,
    start_url: str,
    max_pages: int,
    chunk_size: int,
    overlap: int,
) -> int:
    pages = crawl_website(start_url, max_pages=max_pages)
    chunks = chunk_web_pages(pages, chunk_size, overlap)
    store.delete_source("Website")
    store.upsert(chunks)
    logger.info("Indexed %d chunks from %d ZAIO pages", len(chunks), len(pages))
    return len(chunks)
