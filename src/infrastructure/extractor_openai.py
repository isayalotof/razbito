from __future__ import annotations

import json
import logging
import re

from application.ports import ParameterExtractor
from config import Settings
from domain.document import ExtractedDocument
from domain.prompts import EXTRACTION_PROMPT

from .llm_client import CompletionRequest, OpenAiClient

logger = logging.getLogger(__name__)


class LlmParameterExtractor(ParameterExtractor):
    """Извлечение структурированных параметров из текста документа через LLM."""

    def __init__(self, client: OpenAiClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings

    def extract(self, file_name: str, full_text: str) -> ExtractedDocument:
        request = CompletionRequest(
            model=self._settings.main_model,
            messages=[self._build_message(full_text)],
            max_tokens=self._settings.max_tokens_extract,
            temperature=self._settings.extraction_temperature,
        )
        raw_response = self._client.complete(request)
        data = self._parse_json(raw_response)
        return self._to_document(file_name, data)

    @staticmethod
    def _build_message(text: str) -> dict:
        return {"role": "user", "content": EXTRACTION_PROMPT + text}

    @staticmethod
    def _parse_json(raw: str) -> dict:
        cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        return json.loads(cleaned)

    @staticmethod
    def _to_document(file_name: str, data: dict) -> ExtractedDocument:
        return ExtractedDocument(
            file_name=file_name,
            document_type=data.get("Вид документа"),
            inn=data.get("ИНН документа"),
            kpp=data.get("КПП документа"),
            title=data.get("Наименование Заголовок"),
            counterparty=data.get("Контрагент"),
            summary=data.get("Краткое содержание"),
            question=data.get("Вопрос"),
            creation_date=data.get("Дата создания"),
            send_date=data.get("Дата отправки"),
            registration_number=data.get("Регистрационный номер"),
            outgoing_number=data.get("Номер Исходящего Документа"),
        )
