from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Callable

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from application.ports import FileWatcher

logger = logging.getLogger(__name__)


class _PdfEventHandler(FileSystemEventHandler):
    """Внутренний обработчик: фильтрует PDF и делегирует обработку."""

    def __init__(
        self,
        process_pdf: Callable[[Path], None],
        stable_checks: int,
        stable_interval_seconds: float,
    ) -> None:
        self._process_pdf = process_pdf
        self._stable_checks = stable_checks
        self._stable_interval_seconds = stable_interval_seconds

    def on_created(self, event) -> None:
        if event.is_directory:
            return

        path = Path(event.src_path)
        if path.suffix.lower() != ".pdf":
            logger.info("Пропуск (не PDF): %s", path.name)
            return

        if not self._wait_until_written(path):
            logger.error("Файл исчез или недоступен: %s", path.name)
            return

        try:
            self._process_pdf(path)
            logger.info("Готово: %s", path.name)
        except Exception:
            logger.exception("Ошибка обработки %s", path.name)

    def _wait_until_written(self, path: Path) -> bool:
        last_size = -1
        stable = 0
        while stable < self._stable_checks:
            try:
                size = path.stat().st_size
            except OSError:
                return False

            if size == last_size and size > 0:
                stable += 1
            else:
                stable = 0
                last_size = size

            time.sleep(self._stable_interval_seconds)
        return True


class WatchdogFileWatcher(FileWatcher):
    """Наблюдение за папкой через watchdog."""

    def __init__(
        self,
        watched_folder: Path,
        process_pdf: Callable[[Path], None],
        stable_checks: int = 3,
        stable_interval_seconds: float = 1.0,
    ) -> None:
        self._watched_folder = watched_folder
        self._process_pdf = process_pdf
        self._stable_checks = stable_checks
        self._stable_interval_seconds = stable_interval_seconds
        self._observer = Observer()

    def start(self) -> None:
        handler = _PdfEventHandler(
            self._process_pdf,
            self._stable_checks,
            self._stable_interval_seconds,
        )
        self._observer.schedule(handler, path=str(self._watched_folder), recursive=False)
        self._observer.start()
        logger.info("Мониторинг папки: %s", self._watched_folder)

    def stop(self) -> None:
        self._observer.stop()
        logger.info("Мониторинг остановлен")

    def join(self) -> None:
        self._observer.join()
