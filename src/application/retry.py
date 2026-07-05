from __future__ import annotations

import logging
from typing import Callable, TypeVar

T = TypeVar("T")

logger = logging.getLogger(__name__)


def with_retry(
    attempts: int,
    exceptions: tuple[type[BaseException], ...],
    operation: Callable[[], T],
    description: str = "операция",
) -> T:
    """Универсальная политика повторных попыток."""

    last_error: BaseException | None = None
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except exceptions as error:
            last_error = error
            logger.warning(
                "Ошибка %s (попытка %d/%d): %s",
                description,
                attempt,
                attempts,
                error,
            )

    raise ValueError(
        f"{description} не удалась после {attempts} попыток: {last_error}"
    ) from last_error
