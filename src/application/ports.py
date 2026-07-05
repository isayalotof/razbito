from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable

from domain.document import ExtractedDocument, PageImage, RecognizedText


class PdfRenderer(ABC):
    """Порт: рендеринг PDF-страниц в изображения."""

    @abstractmethod
    def render_pages(self, pdf_path: Path) -> Iterable[PageImage]:
        """Возвращает изображения страниц в порядке следования."""
        ...


class OcrService(ABC):
    """Порт: распознавание текста с изображения страницы."""

    @abstractmethod
    def recognize(self, image: PageImage) -> RecognizedText:
        ...


class ParameterExtractor(ABC):
    """Порт: извлечение структурированных параметров из полного текста документа."""

    @abstractmethod
    def extract(self, file_name: str, full_text: str) -> ExtractedDocument:
        ...


class ResultStorage(ABC):
    """Порт: сохранение результата обработки."""

    @abstractmethod
    def append(self, record: ExtractedDocument) -> None:
        ...


class FileWatcher(ABC):
    """Порт: наблюдение за появлением новых файлов в папке."""

    @abstractmethod
    def start(self) -> None:
        ...

    @abstractmethod
    def stop(self) -> None:
        ...

    @abstractmethod
    def join(self) -> None:
        ...
