# Аналитический отчёт PEcf13 — структура

## Источник данных

SQLite: /root/pef13_curator/analytics.db, таблица queries.

Поля:
- id, ts, anon_user_id — идентификатор и время.
- question, answer — текст вопроса и ответа.
- level — начинающий / продвинутый.
- module, topic, resource_type — фильтры, выбранные пользователем.
- sources — JSON-массив источников (source#chunk_id).
- latency_ms — время ответа.
- cache_hit — 0/1 (зарезервировано).
- needs_human — 1, если куратор отказался отвечать ("нет точного ответа" / "обратитесь к преподавателю").

## Разделы отчёта (за период)

1. Объём
   - всего запросов;
   - период (min/max ts).

2. Темы
   - топ-10 тем по числу запросов (по полю topic / ключевым словам);
   - доля вопросов без точного ответа (needs_human=1) — кандидаты на добавление в FAQ.

3. Уровни
   - распределение запросов по level (начинающий / продвинутый);
   - средняя latency по уровням.

4. Источники
   - топ-10 источников (по полю sources);
   - доля ответов без источника (has_source=False).

5. Качество
   - средняя latency;
   - доля needs_human;
   - доля cache_hit (если включён SQLite-кэш в будущем).

6. Выводы
   - какие темы добавить в лекции/FAQ;
   - какие фильтры популярны;
   - какие источники не используются.

## Как получить данные

В Streamlit: вкладка "Аналитика" — метрики + графики по level и module + таблица последних 20 запросов.

Вручную (SQL):
   sqlite3 /root/pef13_curator/analytics.db "SELECT level, COUNT(*) FROM queries GROUP BY level;"
   sqlite3 /root/pef13_curator/analytics.db "SELECT module, COUNT(*) FROM queries GROUP BY module;"
   sqlite3 /root/pef13_curator/analytics.db "SELECT SUM(needs_human), COUNT(*) FROM queries;"
   sqlite3 /root/pef13_curator/analytics.db "SELECT AVG(latency_ms) FROM queries;"

## Регламент

- Отчёт формируется еженедельно (или по запросу).
- Поля anon_user_id — хэш, персональные данные не хранятся.
- Вопросы с needs_human=1 — в backlog на доработку БЗ.
- Вопросы с пустым sources — проверить, не сломан ли retrieve.

## Дисклеймер

Данные учебные. Реальные ФИО, email, ID студентов не используются. anon_user_id — хэш от идентификатора сессии.
