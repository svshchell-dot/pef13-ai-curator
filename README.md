# PEcf13 — ИИ-куратор образовательной платформы

Учебный проект по курсу «Промпт-инжиниринг 3.0». Реализован на VPS `138.124.92.55` (Ubuntu 22.04), доступен по адресу **https://curator.sv271828.ru**.

> Дисклеймер: проект учебный. База знаний, расписание и задания — вымышленные тестовые данные. Персональные данные студентов не используются.

## Что умеет

- Отвечает на организационные и учебные вопросы студента, опираясь на базу знаний (RAG) и LMS-заглушку.
- Адаптирует стиль ответа под уровень: `начинающий` / `продвинутый`.
- Указывает источник каждого факта: `[Источник: файл#chunk_id]` или `[Источник: schedule.csv#row_N]`.
- Честно отказывается, если в контексте нет ответа («обратитесь к преподавателю»).
- Не выставляет оценки, не меняет расписание, не обещает продление дедлайна.
- Логирует все запросы в SQLite и показывает дашборд аналитики.

## Стек

- Python 3.10, Streamlit, ChromaDB, OpenAI SDK через ProxyAPI (`https://api.proxyapi.ru/v1`).
- Модели: `text-embedding-3-small` (dim 1536), `gpt-4o-mini`.
- SQLite для аналитики (`analytics.db`).
- systemd-сервис `pef13-curator.service`, Cloudflare Tunnel `cloudflared-pef13-curator.service`.
- Домен: `curator.sv271828.ru`.

## Структура

/root/pef13_curator/
├── app.py              # Streamlit UI
├── rag.py              # поиск + промпт + вызов LLM
├── ingest.py           # индексация БЗ в ChromaDB
├── lms_stub.py         # заглушка LMS (CSV/JSON)
├── analytics.py        # логирование в SQLite
├── .env                # ключи (chmod 600)
├── data/
│   ├── kb/             # база знаний (md + manifest.json)
│   ├── lms/            # schedule.csv, assignments.json
│   └── few_shot.jsonl  # примеры good/bad
├── chroma_db/          # векторная БД
├── analytics.db        # логи запросов
└── docs/               # документация

## Запуск

systemctl start pef13-curator
systemctl status pef13-curator

Проверка: `curl -s -o /dev/null -w "%{http_code}\n" https://curator.sv271828.ru/` → `200`.

## Обновление базы знаний

См. `docs/update_kb.md`.

## Документация

- `docs/architecture.md` — архитектура промптов и RAG-схема.
- `docs/prompts.md` — системный промпт, шаблон пользовательского, few-shot.
- `docs/update_kb.md` — инструкция по обновлению БЗ и переиндексации.
- `docs/analytics_report.md` — структура аналитического отчёта.
