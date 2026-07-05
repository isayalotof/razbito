from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PageImage:
    """Изображение одной страницы PDF, закодированное в base64."""

    index: int
    base64_png: str


@dataclass(frozen=True)
class RecognizedText:
    """Текст, распознанный с одной страницы документа."""

    page_index: int
    text: str


@dataclass
class ExtractedDocument:
    """Структурированный результат извлечения параметров из документа."""

    file_name: str
    document_type: str | None = None
    inn: int | None = None
    kpp: int | None = None
    title: str | None = None
    counterparty: str | None = None
    summary: str | None = None
    question: str | None = None
    creation_date: str | None = None
    send_date: str | None = None
    registration_number: str | None = None
    outgoing_number: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "Имя документа": self.file_name,
            "Вид документа": self.document_type,
            "ИНН документа": self.inn,
            "КПП документа": self.kpp,
            "Наименование Заголовок": self.title,
            "Контрагент": self.counterparty,
            "Краткое содержание": self.summary,
            "Вопрос": self.question,
            "Дата создания": self.creation_date,
            "Дата отправки": self.send_date,
            "Регистрационный номер": self.registration_number,
            "Номер Исходящего Документа": self.outgoing_number,
        }
