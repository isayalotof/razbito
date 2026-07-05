from __future__ import annotations

import logging
from pathlib import Path

from domain.document import ExtractedDocument, PageImage, RecognizedText

from .ports import OcrService, ParameterExtractor, PdfRenderer, ResultStorage

logger = logging.getLogger(__name__)


class ProcessDocument:
    """Сценарий использования: обработать один PDF-документ от рендеринга до сохранения."""

    def __init__(
        self,
        renderer: PdfRenderer,
        ocr_service: OcrService,
        extractor: ParameterExtractor,
        storage: ResultStorage,
    ) -> None:
        self._renderer = renderer
        self._ocr_service = ocr_service
        self._extractor = extractor
        self._storage = storage

    def execute(self, pdf_path: Path) -> ExtractedDocument:
        logger.info("Рендер PDF: %s", pdf_path.name)
        pages = list(self._renderer.render_pages(pdf_path))

        recognized_pages = self._recognize_pages(pages)
        full_text = "\n".join(page.text for page in recognized_pages)

        logger.info("Извлечение параметров: %s", pdf_path.name)
        result = self._extractor.extract(pdf_path.name, full_text)

        logger.info("Сохранение результата: %s", pdf_path.name)
        self._storage.append(result)

        return result

    def _recognize_pages(self, pages: list[PageImage]) -> list[RecognizedText]:
        recognized: list[RecognizedText] = []
        total = len(pages)
        for page in pages:
            logger.info("OCR страницы %d/%d", page.index, total)
            recognized.append(self._ocr_service.recognize(page))
        return recognized
