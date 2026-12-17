"""PDF rendering and merging through a real Chromium, when one is installed."""

import asyncio
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

import pytest
from pypdf import PdfReader

from app.services import pdf_export_service


def _chromium_installed() -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            return Path(playwright.chromium.executable_path).exists()
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _chromium_installed(),
    reason="Playwright Chromium is not installed (python -m playwright install chromium)",
)


def _text(pdf_bytes: bytes) -> str:
    return "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf_bytes)).pages)


def test_html_renders_and_merges_through_real_chromium():
    first = asyncio.run(
        pdf_export_service._render_html_to_pdf("<h1>Export check one</h1><p>Letter page</p>")
    )
    second = asyncio.run(pdf_export_service._render_html_to_pdf("<h1>Export check two</h1>"))
    assert first.startswith(b"%PDF-")

    merged = pdf_export_service._merge_pdf_bytes([first, second])

    reader = PdfReader(BytesIO(merged))
    assert len(reader.pages) == 2
    width, height = reader.pages[0].mediabox.width, reader.pages[0].mediabox.height
    assert (round(float(width)), round(float(height))) == (612, 792)
    assert "Export check one" in _text(merged)
    assert "Export check two" in _text(merged)


def test_url_render_waits_for_print_ready_marker():
    html = (
        "<main><h1>Journey print check</h1></main>"
        "<script>setTimeout(() => {"
        "const ready = document.createElement('div');"
        "ready.setAttribute('data-journey-print', 'ready');"
        "ready.textContent = 'Print marker present';"
        "document.body.appendChild(ready);"
        "}, 50);</script>"
    )
    pdf = asyncio.run(pdf_export_service._render_url_to_pdf("data:text/html," + quote(html)))

    text = _text(pdf)
    assert "Journey print check" in text
    assert "Print marker present" in text
