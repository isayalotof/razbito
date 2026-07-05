from __future__ import annotations

import json
import logging
from pathlib import Path

from application.ports import ResultStorage
from domain.document import ExtractedDocument

logger = logging.getLogger(__name__)


class JsonLineStorage(ResultStorage):
    """Хранилище результатов в формате JSONL: одна запись — одна строка."""

    def __init__(self, output_file: Path) -> None:
        self._output_file = output_file

    def append(self, record: ExtractedDocument) -> None:
        self._ensure_directory_exists()
        serialized = json.dumps(record.to_dict(), ensure_ascii=False)
        with open(self._output_file, "a", encoding="utf-8") as file:
            file.write(serialized + "\n")
        logger.debug("Запись сохранена: %s", self._output_file)

    def _ensure_directory_exists(self) -> None:
        self._output_file.parent.mkdir(parents=True, exist_ok=True)
