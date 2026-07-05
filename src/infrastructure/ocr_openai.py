from __future__ import annotations

import logging

from application.ports import OcrService
from config import Settings
from domain.document import PageImage, RecognizedText
from domain.prompts import OCR_PROMPT

from .llm_client import CompletionRequest, OpenAiClient

logger = logging.getLogger(__name__)


class MultimodalOcrService(OcrService):
    """OCR одной страницы через мультимодальную LLM."""

    def __init__(self, client: OpenAiClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings

    def recognize(self, image: PageImage) -> RecognizedText:
        request = CompletionRequest(
            model=self._settings.ocr_model,
            messages=[self._build_message(image)],
            max_tokens=self._settings.max_tokens_ocr,
            temperature=self._settings.ocr_temperature,
        )
        raw_text = self._client.complete(request).strip()
        return RecognizedText(page_index=image.index, text=raw_text)

    @staticmethod
    def _build_message(image: PageImage) -> dict:
        return {
            "role": "user",
            "content": [
                {"type": "text", "text": OCR_PROMPT},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{image.base64_png}"},
                },
            ],
        }
