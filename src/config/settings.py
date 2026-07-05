from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Настройки приложения. Неизменяемы после создания."""

    lm_studio_url: str = "http://localhost:1234/v1"
    api_key: str = "not-needed"
    ocr_model: str = "nuextract3"
    main_model: str = "meta-llama-3.1-8b-instruct"
    watched_folder: Path = Path(r"C:\Users\adminlocal\Desktop\1C\final\Load")
    output_file: Path = Path(r"C:\Users\adminlocal\Desktop\1C\final\data.jsonl")
    render_dpi: int = 170
    max_tokens_ocr: int = 5000
    max_tokens_extract: int = 5000
    extraction_temperature: float = 0.3
    ocr_temperature: float = 0.3
    extraction_attempts: int = 2
    file_stable_checks: int = 3
    file_stable_interval_seconds: float = 1.0
