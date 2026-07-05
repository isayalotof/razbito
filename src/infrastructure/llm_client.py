from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import openai


@dataclass(frozen=True)
class CompletionRequest:
    """Параметры запроса к chat-completions API."""

    model: str
    messages: list[dict[str, Any]]
    max_tokens: int
    temperature: float = 0.3


class OpenAiClient:
    """Тонкая обёртка над OpenAI-совместимым API (LM Studio и т.п.)."""

    def __init__(self, base_url: str, api_key: str) -> None:
        self._client = openai.OpenAI(base_url=base_url, api_key=api_key)

    def complete(self, request: CompletionRequest) -> str:
        response = self._client.chat.completions.create(
            model=request.model,
            messages=request.messages,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
        )
        content = response.choices[0].message.content
        if content is None:
            raise ValueError("Модель вернула пустой ответ")
        return content
