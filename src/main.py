from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

# Делаем пакет src доступным для абсолютных импортов при запуске скриптом.
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from application import ProcessDocument, with_retry
from application.ports import FileWatcher, ParameterExtractor
from config import Settings
from domain.document import ExtractedDocument
from infrastructure import (
    JsonLineStorage,
    LlmParameterExtractor,
    MultimodalOcrService,
    OpenAiClient,
    PyMuPdfRenderer,
    WatchdogFileWatcher,
)
from logging_config import configure_logging

logger = logging.getLogger(__name__)


def _build_settings() -> Settings:
    return Settings()


def _build_file_processor(settings: Settings) -> ProcessDocument:
    llm_client = OpenAiClient(
        base_url=settings.lm_studio_url,
        api_key=settings.api_key,
    )

    renderer = PyMuPdfRenderer(dpi=settings.render_dpi)
    ocr_service = MultimodalOcrService(llm_client, settings)
    extractor: ParameterExtractor = LlmParameterExtractor(llm_client, settings)

    # Политика повторных попыток применяется к нестабильному LLM-извлечению.
    extractor = _RetryingParameterExtractor(
        inner=extractor,
        attempts=settings.extraction_attempts,
    )

    storage = JsonLineStorage(output_file=settings.output_file)

    return ProcessDocument(
        renderer=renderer,
        ocr_service=ocr_service,
        extractor=extractor,
        storage=storage,
    )


class _RetryingParameterExtractor(ParameterExtractor):
    """Декоратор: повторяет извлечение при ошибках парсинга JSON."""

    def __init__(self, inner: ParameterExtractor, attempts: int) -> None:
        self._inner = inner
        self._attempts = attempts

    def extract(self, file_name: str, full_text: str) -> ExtractedDocument:
        return with_retry(
            attempts=self._attempts,
            exceptions=(ValueError,),
            operation=lambda: self._inner.extract(file_name, full_text),
            description="извлечение параметров",
        )


def _build_watcher(settings: Settings, processor: ProcessDocument) -> FileWatcher:
    return WatchdogFileWatcher(
        watched_folder=settings.watched_folder,
        process_pdf=processor.execute,
        stable_checks=settings.file_stable_checks,
        stable_interval_seconds=settings.file_stable_interval_seconds,
    )


def main() -> None:
    configure_logging()

    settings = _build_settings()
    processor = _build_file_processor(settings)
    watcher = _build_watcher(settings, processor)

    watcher.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        watcher.stop()
        logger.info("Завершение работы по запросу пользователя")
    finally:
        watcher.join()


if __name__ == "__main__":
    main()
