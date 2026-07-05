# PDF Document Pipeline

Обработка PDF-документов: OCR через локальную мультимодальную LLM → извлечение структурированных параметров → запись в JSONL.

## Архитектура

Структура проекта построена по принципам **Clean Architecture** (Robert C. Martin):

- `domain/` — чистые сущности и бизнес-правила, не зависят от инфраструктуры.
- `application/` — сценарии использования и порты (абстракции).
- `infrastructure/` — конкретные реализации портов (PyMuPDF, OpenAI, watchdog, JSONL).
- `config/` — неизменяемая конфигурация приложения.
- `main.py` — композиционный корень (composition root), где собираются все зависимости.

## Установка

```bash
pip install -r requirements.txt
```

Или как редактируемый пакет:

```bash
pip install -e .
```

## Запуск

```bash
# Вариант 1: напрямую скриптом
python src/main.py

# Вариант 2: как модуль (рекомендуется)
PYTHONPATH=src python -m src.main
```

## Структура

```
.
├── legacy/
│   └── kode.py              # исходный однофайловый скрипт
├── src/
│   ├── __init__.py
│   ├── main.py              # точка входа / composition root
│   ├── logging_config.py
│   ├── config/
│   │   └── settings.py
│   ├── domain/
│   │   ├── document.py
│   │   └── prompts.py
│   ├── application/
│   │   ├── ports.py
│   │   ├── retry.py
│   │   └── use_cases.py
│   └── infrastructure/
│       ├── llm_client.py
│       ├── pdf_pymupdf.py
│       ├── ocr_openai.py
│       ├── extractor_openai.py
│       ├── storage_jsonl.py
│       └── watcher_watchdog.py
├── pyproject.toml
├── requirements.txt
└── README.md
```
