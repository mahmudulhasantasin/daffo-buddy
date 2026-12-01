"""Full-text and slide-image extractor for PPTX and DOCX files (no chunking, no RAG)."""
from __future__ import annotations
import io
import logging
from typing import List, Tuple

logger = logging.getLogger("daffo.services.text_extract")


def _collect_shape_texts(shapes, out_lines: List[str]) -> None:
    """Recursively collect text from text frames, tables, and grouped shapes."""
    for shape in shapes:
        if getattr(shape, "has_text_frame", False):
            for para in shape.text_frame.paragraphs:
                line = " ".join(run.text for run in para.runs).strip() or para.text.strip()
                if line:
                    out_lines.append(line)
        if getattr(shape, "has_table", False):
            for row in shape.table.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                row_txt = " | ".join(c for c in cells if c)
                if row_txt:
                    out_lines.append(row_txt)
        if getattr(shape, "shapes", None) is not None:
            _collect_shape_texts(shape.shapes, out_lines)


def _collect_shape_images(shapes, out_images: List[Tuple[bytes, str]]) -> None:
    """Recursively collect embedded image blobs from shapes and grouped shapes."""
    for shape in shapes:
        if hasattr(shape, "image"):
            try:
                img = shape.image
                out_images.append((img.blob, img.content_type or "image/png"))
            except Exception:
                pass
        if getattr(shape, "shapes", None) is not None:
            _collect_shape_images(shape.shapes, out_images)


def inspect_pptx(file_bytes: bytes) -> dict:
    """Inspect a PPTX presentation for full text AND which slides contain diagrams/images."""
    from pptx import Presentation

    prs = Presentation(io.BytesIO(file_bytes))
    slides_text: List[str] = []
    slides_with_images: List[int] = []

    for i, slide in enumerate(prs.slides, start=1):
        lines: List[str] = []
        _collect_shape_texts(slide.shapes, lines)
        if getattr(slide, "has_notes_slide", False) and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                lines.append(f"[Notes]: {notes}")
        if lines:
            slides_text.append(f"--- Slide {i} ---\n" + "\n".join(lines))

        imgs: List[Tuple[bytes, str]] = []
        _collect_shape_images(slide.shapes, imgs)
        if imgs:
            slides_with_images.append(i)

    return {
        "total_slides": len(prs.slides),
        "full_text": "\n\n".join(slides_text) if slides_text else None,
        "slides_with_images": slides_with_images,
    }


def extract_pptx_slide_images(file_bytes: bytes, slide_number: int) -> Tuple[List[Tuple[bytes, str]], str, int]:
    """Extract all embedded images and text from a single 1-indexed PPTX slide."""
    from pptx import Presentation

    prs = Presentation(io.BytesIO(file_bytes))
    total = len(prs.slides)
    if total == 0:
        raise ValueError("Presentation has no slides.")
    if slide_number < 1 or slide_number > total:
        raise ValueError(f"Slide {slide_number} out of range (1-{total}).")

    slide = prs.slides[slide_number - 1]
    images: List[Tuple[bytes, str]] = []
    _collect_shape_images(slide.shapes, images)

    lines: List[str] = []
    _collect_shape_texts(slide.shapes, lines)
    text = "\n".join(lines).strip()
    return images, text, total


def extract_pptx_text(file_bytes: bytes) -> str:
    """Extract all text from a PPTX file (paragraphs, tables, groups, speaker notes)."""
    return inspect_pptx(file_bytes)["full_text"] or ""


def extract_docx_text(file_bytes: bytes) -> str:
    """Extract all text from a DOCX file (paragraphs and tables)."""
    from docx import Document

    doc = Document(io.BytesIO(file_bytes))
    blocks: List[str] = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            row_txt = " | ".join(c for c in cells if c)
            if row_txt:
                blocks.append(row_txt)
    return "\n\n".join(blocks)


def extract_text(file_bytes: bytes, mime_type: str) -> str | None:
    """Route to correct extractor based on MIME type. Returns None for unsupported types."""
    if mime_type == "application/vnd.openxmlformats-officedocument.presentationml.presentation":
        return extract_pptx_text(file_bytes)
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return extract_docx_text(file_bytes)
    return None
