"""PDF page → PNG renderer (in-memory, zero disk footprint)."""
import io
import logging
from typing import Tuple
import pypdfium2

logger = logging.getLogger("daffo.services.preview")


def render_pdf_page_to_png(pdf_bytes: bytes, page_number: int = 1, scale: float = 2.0) -> Tuple[bytes, int, int]:
    """Render one PDF page to PNG bytes in RAM.

    Args:
        pdf_bytes:   Raw PDF binary
        page_number: 1-indexed page number
        scale:       Rendering DPI multiplier (1.0 = 72dpi, 2.0 = 144dpi, 4.0 = 288dpi)

    Returns:
        Tuple of (png_bytes, page_number, total_pages)
    """
    scale = max(0.5, min(float(scale), 4.0))
    doc = None
    try:
        doc = pypdfium2.PdfDocument(pdf_bytes)
        total = len(doc)
        if total == 0:
            raise ValueError("PDF has no pages.")
        if page_number < 1 or page_number > total:
            raise ValueError(f"Page {page_number} out of range (1–{total}).")
        page = doc[page_number - 1]
        rendered = page.render(scale=scale).to_pil()
        buf = io.BytesIO()
        rendered.save(buf, format="PNG")
        return buf.getvalue(), page_number, total
    except Exception as e:
        logger.error(f"PDF render error: {e}")
        raise ValueError(f"Failed to render PDF page: {e}")
    finally:
        if doc is not None:
            try:
                doc.close()
            except Exception:
                pass
