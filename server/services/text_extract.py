"""Full-text extractor for PPTX and DOCX files (no chunking, no RAG)."""
import io
import logging

logger = logging.getLogger("daffo.services.text_extract")


def extract_pptx_text(file_bytes: bytes) -> str:
    """Extract all text from a PPTX file, slide by slide."""
    from pptx import Presentation
    prs = Presentation(io.BytesIO(file_bytes))
    slides_text = []
    for i, slide in enumerate(prs.slides, start=1):
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    line = " ".join(run.text for run in para.runs).strip()
                    if line:
                        texts.append(line)
        if texts:
            slides_text.append(f"--- Slide {i} ---\n" + "\n".join(texts))
    return "\n\n".join(slides_text)


def extract_docx_text(file_bytes: bytes) -> str:
    """Extract all text from a DOCX file, paragraph by paragraph."""
    from docx import Document
    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n\n".join(paragraphs)


def extract_text(file_bytes: bytes, mime_type: str) -> str | None:
    """Route to correct extractor based on MIME type. Returns None for unsupported types."""
    if "presentation" in mime_type or mime_type == "application/vnd.ms-powerpoint":
        return extract_pptx_text(file_bytes)
    if "wordprocessingml" in mime_type or mime_type == "application/msword":
        return extract_docx_text(file_bytes)
    return None  # PDF — handled by preview_service
