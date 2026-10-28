import pytest
from unittest.mock import patch

from src.ingestion import _normalize_extracted_text, chunk_pages, extract_pages


def test_normalize_extracted_text_repairs_spaced_letter_pdf_text():
    assert _normalize_extracted_text("W e l c o m e  T o  Z a i o 2 0 2 6") == (
        "Welcome  To  Zaio 2026"
    )


def test_chunk_pages_keeps_page_source_and_stable_ids():
    pages = [(3, "Assessment\n\nYour final grade is based on projects and exams.")]
    first = chunk_pages(pages, "handbook.pdf", chunk_size=100, overlap=10)
    second = chunk_pages(pages, "handbook.pdf", chunk_size=100, overlap=10)

    assert first == second
    assert first[0].source == "handbook.pdf"
    assert first[0].page == 3
    assert "final grade" in first[0].text


def test_chunk_pages_splits_long_paragraphs_with_overlap():
    chunks = chunk_pages([(1, "abcdefghij" * 4)], "handbook.pdf", 15, 3)

    assert len(chunks) > 1
    assert all(len(chunk.text) <= 15 for chunk in chunks)
    assert chunks[0].text[-3:] == chunks[1].text[:3]


def test_chunk_pages_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_pages([(1, "text")], "handbook.pdf", 100, 100)


def test_extract_pages_preserves_pdf_page_numbers_and_cleans_whitespace(tmp_path):
    pdf_path = tmp_path / "handbook.pdf"
    pdf_path.write_bytes(b"fake pdf for mocked reader")
    first_page = type("Page", (), {"extract_text": lambda self: "A   \n\n\nB"})()
    second_page = type("Page", (), {"extract_text": lambda self: ""})()
    reader = type("Reader", (), {"pages": [first_page, second_page]})()

    with patch("src.ingestion.PdfReader", return_value=reader):
        assert extract_pages(pdf_path) == [(1, "A\n\nB")]


def test_extract_pages_rejects_missing_pdf(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract_pages(tmp_path / "missing.pdf")
