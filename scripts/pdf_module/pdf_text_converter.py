"""PDF → Markdown converter with dual-column awareness and italic markup.

Inspired by proofpdf; adapted for the codex-code-pdf-academic-proofreader
pipeline. Uses PyMuPDF to produce structured Markdown with HTML tags for
italics and page markers [[PAGE=N]].
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator

try:
    import fitz  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    import sys, os
    deps = Path(os.environ.get("PDFDEPS_PATH", "/private/tmp/pdfdeps"))
    if deps.exists():
        sys.path.insert(0, str(deps))
    import fitz  # type: ignore


def _italic_flag() -> int:
    try:
        return int(fitz.TEXT_FONT_ITALIC)  # type: ignore[attr-defined]
    except Exception:
        return 2


def _is_italic_span(span: dict[str, object]) -> bool:
    font = str(span.get("font", "")).lower()
    flags = int(span.get("flags", 0) or 0)
    return bool(flags & _italic_flag()) or "italic" in font or "oblique" in font


def _span_text(span: dict[str, object]) -> str:
    chars = span.get("chars", [])
    return "".join(str(c.get("c", "")) for c in chars)


def _line_text(line: dict[str, object], apply_markup: bool = True) -> str:
    spans = line.get("spans", [])
    if not spans:
        return ""
    parts: list[str] = []
    for span in spans:
        text = _span_text(span)
        if not text.strip():
            continue
        if apply_markup and _is_italic_span(span):
            parts.append(f"<i>{text}</i>")
        else:
            parts.append(text)
    return "".join(parts)


def _classify_blocks(blocks: list[tuple], page_rect: fitz.Rect) -> tuple[list[tuple], list[tuple], list[tuple]]:
    """Classify text blocks into left column, right column, and full-width.

    Uses the actual page midpoint. Full-width blocks are identified by their
    width relative to the page width, not by fixed pixel thresholds, so that
    page headers/footers are correctly classified.
    """
    if not blocks:
        return [], [], []
    page_width = page_rect.width
    mid = page_width / 2

    left: list[tuple] = []
    right: list[tuple] = []
    full: list[tuple] = []

    for b in blocks:
        x0, _, x1, _, text, *_ = b
        if not text.strip() or x1 - x0 < 10:
            continue
        block_width = x1 - x0
        center = (x0 + x1) / 2
        # Full-width: wide enough (>50% page width) or spans the central region
        is_full = (
            block_width > page_width * 0.50
            or (x0 < page_width * 0.25 and x1 > page_width * 0.75)
        )
        if is_full:
            full.append(b)
        elif center < mid:
            left.append(b)
        else:
            right.append(b)

    return left, right, full


def _sort_dual_column(blocks: list[tuple], page_rect: fitz.Rect) -> list[tuple]:
    """Sort blocks for dual-column layout: header → merged body → footer.

    Single-column pages are returned in natural top-to-bottom order.
    For dual-column pages, full-width body blocks (figures, tables, captions)
    are merged at their natural y-position rather than being bunched between
    the two columns.
    """
    left, right, full = _classify_blocks(blocks, page_rect)
    is_dual = len(left) >= 3 and len(right) >= 3
    if not is_dual:
        return sorted(blocks, key=lambda b: (b[1], b[0]))

    # Any block in the top/bottom margin is a header/footer regardless of its
    # x-position, so that page headers/footers mis-classified as left/right are
    # removed from the dual-column body.
    margin = 80  # pt
    header = [b for b in left + right + full if b[3] < margin]
    footer = [b for b in left + right + full if b[1] > page_rect.height - margin]
    header_set = set(header)
    footer_set = set(footer)

    # Build the body from all blocks that are not header/footer, sorted by
    # vertical position then horizontal position.  This naturally produces
    # left-before-right reading order for each line and interleaves full-width
    # captions/figures at their correct y-position.
    body = [b for b in left + right + full
            if b not in header_set and b not in footer_set]
    body.sort(key=lambda b: (b[1], b[0]))

    result: list[tuple] = []
    result.extend(sorted(header, key=lambda b: b[1]))
    result.extend(body)
    result.extend(sorted(footer, key=lambda b: b[1]))
    return result


def _page_to_markdown(page: fitz.Page, page_no: int, apply_markup: bool = True) -> str:
    """Convert a single PDF page to Markdown text."""
    raw = page.get_text("rawdict")
    blocks: list[tuple] = []
    for block in raw.get("blocks", []):
        if block.get("type") != 0:
            continue
        bbox = block.get("bbox", (0, 0, 0, 0))
        lines = block.get("lines", [])
        line_texts: list[str] = []
        for line in lines:
            txt = _line_text(line, apply_markup=apply_markup)
            if txt.strip():
                line_texts.append(txt)
        if line_texts:
            # Join lines inside the same block with newlines so AI can see
            # original line boundaries; separate blocks with blank lines.
            paragraph = "\n".join(line_texts)
            blocks.append((bbox[0], bbox[1], bbox[2], bbox[3], paragraph))

    sorted_blocks = _sort_dual_column(blocks, page.rect)
    paragraphs = [b[4] for b in sorted_blocks if b[4].strip()]

    if not paragraphs:
        return ""

    md = f"\n[[PAGE={page_no}]]\n\n"
    md += "\n\n".join(paragraphs)
    return md


def pdf_to_markdown(pdf_path: Path, apply_markup: bool = True) -> str:
    """Convert an entire PDF to Markdown with page markers and italic markup."""
    doc = fitz.open(pdf_path)
    try:
        parts: list[str] = []
        for page_no, page in enumerate(doc, start=1):
            md = _page_to_markdown(page, page_no, apply_markup=apply_markup)
            if md:
                parts.append(md)
        return "\n".join(parts)
    finally:
        doc.close()
