# Архитектура PEcf13 — ИИ-куратор

## Общая схема

Студент (вопрос + level + фильтры)
  -> Streamlit app.py
    -> lms_stub.search_lms(q): data/lms/schedule.csv, assignments.json (факты о дедлайнах/заданиях)
    -> rag.answer_question(q, level, top_k, lms_context, filters):
         - rag.retrieve(q, top_k, where=build_where(filters)) -> ChromaDB (chroma_db, коллекция course_kb)
         - format_context(chunks, lms_context): строки "[Источник: source#chunk_id] текст"
         - SYSTEM_PROMPT + few_shot (data/few_shot.jsonl)
         - OpenAI SDK -> ProxyAPI https://api.proxyapi.ru/v1 (gpt-4o-mini, text-embedding-3-small)
    -> ответ студенту (Markdown) + источники
    -> analytics.log_query(...) -> analytics.db (таблица queries)

## Роли промптов

1. Системный промпт (rag.SYSTEM_PROMPT): роль куратора, стиль под уровень, жёсткие правила (только контекст, ссылка на источник, отказ при отсутствии ответа, не выставлять оценки, не менять расписание).
2. Few-shot (data/few_shot.jsonl): 2 good + 2 bad. Bad помечаются префиксом [НЕПРАВИЛЬНЫЙ ОТВЕТ — так нельзя], чтобы модель видела антипримеры.
3. Пользовательский промпт: собирается динамически — "Контекст: <format_context> Вопрос студента: <q>".

## RAG-схема

Индексация (ingest.py):
- читает data/kb/manifest.json (4 файла: 3 лекции + FAQ);
- чанкинг: size=700, overlap=100 символов, chunk_text с корректным выходом по end == len(text);
- эмбеддинги через ProxyAPI text-embedding-3-small (dim 1536);
- upsert в ChromaDB с метаданными: source, module, topic, resource_type, level, chunk_id;
- итог: 5 чанков, collection.count() == 5.

Поиск (rag.retrieve):
- эмбеддинг вопроса -> collection.query(query_embeddings=[...], n_results=top_k, where=...);
- where собирается из фильтров module, topic, resource_type, level (через $and при >1 условии);
- возвращает список {text, meta}.

Сборка контекста (rag.format_context):
- каждый чанк -> строка "[Источник: <source>#<chunk_id>] <text>";
- LMS-контекст добавляется отдельным блоком со своими [Источник: schedule.csv#row_N] / [Источник: assignments.json#aN].

## Ограничения и дисклеймер

- Куратор не выставляет оценки, не комментирует баллы.
- Не меняет расписание и не обещает продление дедлайнов.
- Не решает ДЗ целиком — даёт подсказки и опору на лекции.
- Если в контексте нет ответа — отвечает "В материалах курса нет точного ответа. Обратитесь к преподавателю".
- Данные в БЗ и LMS — вымышленные тестовые. Персональные данные студентов не используются.

## Инфраструктура

- VPS 138.124.92.55 (Ubuntu 22.04), порт 8501.
- systemd-сервис pef13-curator.service (Streamlit, автозапуск).
- Cloudflare Tunnel cloudflared-pef13-curator.service -> https://curator.sv271828.ru.
- Порт 8501 не пересекается с занятыми (80, 443, 5678, 7860, 8000, 8001, 8090).
- Проект изолирован в /root/pef13_curator/, существующие сервисы не затронуты.

## Связанные файлы

- rag.py, ingest.py, lms_stub.py, analytics.py, app.py.
- docs/prompts.md, docs/update_kb.md, docs/analytics_report.md.
