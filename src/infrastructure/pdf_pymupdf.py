from __future__ import annotations

import base64
import logging
from pathlib import Path
from typing import Iterable

import fitz

from application.ports import PdfRenderer
from domain.document import PageImage

logger = logging.getLogger(__name__)


class PyMuPdfRenderer(PdfRenderer):
    """Рендерит PDF в PNG через PyMuPDF, без записи на диск."""

    def __init__(self, dpi: int) -> None:
        self._dpi = dpi

    def render_pages(self, pdf_path: Path) -> Iterable[PageImage]:
        logger.debug("Открытие PDF: %s", pdf_path)
        with fitz.open(pdf_path) as document:
            for index, page in enumerate(document, start=1):
                pixmap = page.get_pixmap(dpi=self._dpi, alpha=False)
                image_bytes = pixmap.tobytes("png")
                base64_image = base64.b64encode(image_bytes).decode("utf-8")
                yield PageImage(index=index, base64_png=base64_image)
