from __future__ import annotations

import base64
import json
import logging
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF
import openai
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("doc-pipeline")


# ----------------------------------------------------------------------------
# Конфигурация
# ----------------------------------------------------------------------------

@dataclass
class Config:
    lm_studio_url: str = "http://localhost:1234/v1"
    api_key: str = "not-needed"
    ocr_model: str = "nuextract3"
    main_model: str = "meta-llama-3.1-8b-instruct"
    watched_folder: Path = Path(r"C:\Users\adminlocal\Desktop\1C\final\Load")
    output_file: Path = Path(r"C:\Users\adminlocal\Desktop\1C\final\data.jsonl")
    render_dpi: int = 170
    max_tokens_ocr: int = 5000
    max_tokens_extract: int = 5000


EXTRACTION_PROMPT = """Ты — эксперт по анализу текста документов после OCR-обработки PDF.
Извлеки параметры из текста и верни строго один JSON-объект без пояснений и без markdown.

Структура:
{
  "Вид документа": "строка",
  "ИНН документа": число или null,
  "КПП документа": число или null,
  "Наименование Заголовок": "строка",
  "Контрагент": "строка" или null,
  "Краткое содержание": "строка",
  "Вопрос": "строка",
  "Дата создания": "ДД.ММ.ГГГГ" или null,
  "Дата отправки": "ДД.ММ.ГГГГ" или null,
  "Регистрационный номер": "строка" или null,
  "Номер Исходящего Документа": "строка" или null
}

Правила:
- Вид документа — одна из категорий: "Бухгалтерский документ", "Госкорпорация",
  "Договор", "Обращения граждан", "Общий входящий документ (письмо)".
  Акт сдачи-приёмки выполненных работ относится к категории "Договор".
- ИНН — 10 или 12 цифр, ищи в шапке документа. КПП — 9 цифр.
- Контрагент — вторая сторона сделки. АО "ФЦНИВТ "СНПО "Элерон" не указывай, это наша организация.
- Вопрос — одна из категорий: Административное управление, Безопасность,
  Вопросы Главного инженера, Вопросы Директора по внутреннему контролю,
  Вопросы по гражданской обороне и чрезвычайным ситуациям, Вопросы транспортного управления,
  Дирекция по качеству, Договорная деятельность, Закупочная деятельность, Инжиниринг,
  Информационные технологии, Международные проекты,
  Научно-технический центр "Трансвязьбезопасность", Основная деятельность,
  Правовое управление, СФЗ, Управление персоналом, Финансы и бухгалтерия.
- Даты строго в формате ДД.ММ.ГГГГ. Не найдено — null. Не придумывай данные.

Текст документа:
"""

OCR_PROMPT = (
    "Извлеки весь текст с изображения. Ничего не добавляй и не меняй, "
    "кроме исправления явных ошибок распознавания."
)

RESULT_KEYS = [
    "Имя документа", "Вид документа", "ИНН документа", "КПП документа",
    "Наименование Заголовок", "Контрагент", "Краткое содержание", "Вопрос",
    "Дата создания", "Дата отправки", "Регистрационный номер",
    "Номер Исходящего Документа",
]


# ----------------------------------------------------------------------------
# Работа с PDF
# ----------------------------------------------------------------------------

def pdf_pages_as_base64(pdf_path: Path, dpi: int) -> list[str]:
    """Рендерит страницы PDF в PNG и возвращает base64-строки. Без записи на диск."""
    pages = []
    with fitz.open(pdf_path) as doc:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            pages.append(base64.b64encode(pix.tobytes("png")).decode("utf-8"))
    return pages


# ----------------------------------------------------------------------------
# LLM-задачи
# ----------------------------------------------------------------------------

class BaseLLMTask(ABC):
    """build_message строит сообщения, run отправляет их и парсит ответ. Только так."""

    def __init__(self, cfg: Config, model: str, max_tokens: int, temperature: float = 0.3):
        self._client = openai.OpenAI(base_url=cfg.lm_studio_url, api_key=cfg.api_key)
        self._model = model
        self._max_tokens = max_tokens
        self._temperature = temperature

    @abstractmethod
    def build_message(self, **kwargs) -> list[dict]:
        ...

    def parse_response(self, raw: str):
        return raw

    def run(self, **kwargs):
        messages = self.build_message(**kwargs)
        response = self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            max_tokens=self._max_tokens,
            temperature=self._temperature,
        )
        return self.parse_response(response.choices[0].message.content)


class PageOCR(BaseLLMTask):
    """OCR одной страницы через мультимодальную модель."""

    def __init__(self, cfg: Config):
        super().__init__(cfg, cfg.ocr_model, cfg.max_tokens_ocr)

    def build_message(self, image_b64: str) -> list[dict]:
        return [{
            "role": "user",
            "content": [
                {"type": "text", "text": OCR_PROMPT},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}"}},
            ],
        }]

    def parse_response(self, raw: str) -> str:
        return raw.strip()


class ParameterExtractor(BaseLLMTask):
    """Извлечение структурированных параметров из текста документа."""

    def __init__(self, cfg: Config):
        super().__init__(cfg, cfg.main_model, cfg.max_tokens_extract)

    def build_message(self, text: str) -> list[dict]:
        # Главное исправление: текст документа теперь реально уходит в модель.
        return [{"role": "user", "content": EXTRACTION_PROMPT + text}]

    def parse_response(self, raw: str) -> dict:
        cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        data = json.loads(cleaned)  # JSONDecodeError ловим уровнем выше
        # Гарантируем полный набор ключей: отсутствующие -> None, лишние отбрасываем
        return {key: data.get(key) for key in RESULT_KEYS if key != "Имя документа"}


# ----------------------------------------------------------------------------
# Пайплайн и хранилище
# ----------------------------------------------------------------------------

class DocumentPipeline:
    def __init__(self, cfg: Config):
        self._cfg = cfg
        self._ocr = PageOCR(cfg)
        self._extractor = ParameterExtractor(cfg)

    def process(self, pdf_path: Path) -> dict:
        log.info("Рендер PDF: %s", pdf_path.name)
        pages = pdf_pages_as_base64(pdf_path, self._cfg.render_dpi)

        texts = []
        for i, page_b64 in enumerate(pages, start=1):
            log.info("OCR страницы %d/%d", i, len(pages))
            texts.append(self._ocr.run(image_b64=page_b64))
        full_text = "\n".join(texts)

        log.info("Извлечение параметров")
        params = self._extract_with_retry(full_text)
        params["Имя документа"] = pdf_path.name
        return params

    def _extract_with_retry(self, text: str, attempts: int = 2) -> dict:
        last_error = None
        for attempt in range(1, attempts + 1):
            try:
                return self._extractor.run(text=text)
            except json.JSONDecodeError as e:
                last_error = e
                log.warning("Невалидный JSON от модели (попытка %d/%d)", attempt, attempts)
        raise ValueError(f"Модель не вернула валидный JSON: {last_error}")


def append_result(path: Path, record: dict) -> None:
    """Одна запись — одна строка JSONL. Не нужно читать и перезаписывать весь файл."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# ----------------------------------------------------------------------------
# Мониторинг папки
# ----------------------------------------------------------------------------

def wait_until_written(path: Path, checks: int = 3, interval: float = 1.0) -> bool:
    """Файл дописан, если размер не меняется несколько проверок подряд."""
    last_size = -1
    stable = 0
    while stable < checks:
        try:
            size = path.stat().st_size
        except OSError:
            return False
        if size == last_size and size > 0:
            stable += 1
        else:
            stable = 0
            last_size = size
        time.sleep(interval)
    return True


class PDFHandler(FileSystemEventHandler):
    def __init__(self, pipeline: DocumentPipeline, output_file: Path):
        self._pipeline = pipeline
        self._output_file = output_file

    def on_created(self, event):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() != ".pdf":
            log.info("Пропуск (не PDF): %s", path.name)
            return
        if not wait_until_written(path):
            log.error("Файл исчез или недоступен: %s", path.name)
            return
        try:
            record = self._pipeline.process(path)
            append_result(self._output_file, record)
            log.info("Готово: %s", path.name)
        except Exception:
            # Один битый документ не должен ронять весь мониторинг
            log.exception("Ошибка обработки %s", path.name)


def main():
    cfg = Config()
    pipeline = DocumentPipeline(cfg)
    handler = PDFHandler(pipeline, cfg.output_file)

    observer = Observer()
    observer.schedule(handler, path=str(cfg.watched_folder), recursive=False)
    observer.start()
    log.info("Мониторинг папки: %s", cfg.watched_folder)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        log.info("Мониторинг остановлен")
    observer.join()


if __name__ == "__main__":
    main()