# Обновление базы знаний PEcf13

## Когда обновлять

- Добавился новый учебный материал (лекция, методичка, FAQ).
- Изменились формулировки в существующих материалах.
- Изменились метаданные (модуль, тема, тип ресурса).

## Шаги

1. Добавить файл в data/kb/ (формат .md или .txt).
   Путь: /root/pef13_curator/data/kb/<new_file>.md

2. Добавить запись в data/kb/manifest.json:
   {
     "file": "<new_file>.md",
     "source": "<new_file>.md",
     "module": "Модуль N",
     "topic": "Тема",
     "resource_type": "лекция" | "методичка" | "FAQ",
     "level": "любой" | "начинающий" | "продвинутый"
   }
   ВАЖНО: source — уникальный идентификатор, он попадёт в [Источник: source#chunk_id].
   ВАЖНО: level="любой" означает, что чанк доступен для обоих уровней.

3. Переиндексировать:
   cd /root/pef13_curator && ./venv/bin/python ingest.py
   Ожидаемо: строки "файл : N chunks" и "TOTAL chunks: N | collection.count(): N".

4. Проверить количество чанков:
   ./venv/bin/python -c "import chromadb; print(chromadb.PersistentClient('./chroma_db').get_collection('course_kb').count())"

5. Перезапустить Streamlit:
   systemctl restart pef13-curator

6. Проверить в браузере https://curator.sv271828.ru — задать вопрос по новой теме,
   убедиться, что в ответе появился [Источник: <new_file>.md#N].

## Полная переиндексация (если что-то пошло не так)

Удалить старую коллекцию и пересоздать:
   cd /root/pef13_curator
   rm -rf chroma_db
   ./venv/bin/python ingest.py

После этого collection.count() должен совпасть с ожидаемым числом чанков.

## Правила чанкинга (ingest.py)

- size = 700 символов
- overlap = 100 символов
- chunk_text корректно выходит по end == len(text)
- Эмбеддинги: text-embedding-3-small (dim 1536) через ProxyAPI https://api.proxyapi.ru/v1

## Что НЕ делать

- Не менять модель эмбеддинга без переиндексации: размерность должна совпадать (1536 для text-embedding-3-small).
- Не переносить chroma_db между машинами (внутри sqlite абсолютные пути) — при переезде удалить и переиндексировать.
- Не редактировать chroma.sqlite3 вручную.
- Не удалять manifest.json — без него ingest.py не знает, какие файлы индексировать.

## Обновление LMS-заглушки

- Расписание: data/lms/schedule.csv (колонки id, module, event, deadline, source).
- Задания: data/lms/assignments.json (массив объектов с id, module, title, description, deadline, difficulty).
- После правки — перезапустить Streamlit: systemctl restart pef13-curator.
- Переиндексация НЕ требуется: LMS читается напрямую в lms_stub.search_lms(q).

## Обновление few-shot примеров

- Файл: data/few_shot.jsonl (одна JSON-строка на пример, поле type: good | bad).
- После правки — перезапустить Streamlit.
- Few-shot подгружается динамически в rag.load_few_shot() при каждом запросе.
