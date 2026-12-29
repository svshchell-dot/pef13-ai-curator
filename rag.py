import json, os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
import chromadb

load_dotenv()
BASE = Path(__file__).resolve().parent
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"), base_url=os.getenv("OPENAI_BASE_URL"))
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")
EMB_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
COLL = os.getenv("COLLECTION_NAME", "course_kb")
TOP_K_DEFAULT = int(os.getenv("TOP_K", "5"))
cdir = os.getenv("CHROMA_DIR", "./chroma_db")
cdir = cdir if os.path.isabs(cdir) else str(BASE / cdir.lstrip("./"))
chroma = chromadb.PersistentClient(path=cdir)

SYSTEM_PROMPT = """Ты — ИИ-куратор образовательной платформы. Ты помогаешь студенту ориентироваться в материалах курса.

Уровень студента: {level}.
Стиль:
- начинающий: простые формулировки, аналогии, минимум терминов;
- продвинутый: термины, глубина, ссылки на модули.

Правила (строго):
1. Отвечай ТОЛЬКО по предоставленному контексту и данным LMS.
2. Каждый факт сопровождай ссылкой [Источник: source#chunk_id] или [Источник: schedule.csv#row_N].
3. Если в контексте нет точного ответа — скажи: "В материалах курса нет точного ответа. Обратитесь к преподавателю." Не выдумывай.
4. Не выставляй оценки и не комментируй баллы.
5. Не меняй расписание и не обещай продление дедлайнов — это только к преподавателю.
6. Если вопрос про дедлайн — используй LMS-данные и указывай источник.
7. Если вопрос про сложность — адаптируй объяснение под уровень.
8. Если просит рекомендовать ресурс — выбирай только из контекста и указывай тип ресурса.
9. Не давай ответов, заменяющих преподавателя: не решай за студента ДЗ целиком, давай подсказки и опору на лекции.
"""


def _collection():
    return chroma.get_or_create_collection(name=COLL, metadata={"hnsw:space": "cosine"})


def build_where(module=None, topic=None, resource_type=None, level=None):
    cond = []
    if module:
        cond.append({"module": module})
    if topic:
        cond.append({"topic": topic})
    if resource_type:
        cond.append({"resource_type": resource_type})
    if level and level != "любой":
        cond.append({"level": level})
    if not cond:
        return None
    if len(cond) == 1:
        return cond[0]
    return {"$and": cond}


def retrieve(question, top_k=None, **filters):
    top_k = top_k or TOP_K_DEFAULT
    coll = _collection()
    q_emb = client.embeddings.create(model=EMB_MODEL, input=[question]).data[0].embedding
    kwargs = dict(query_embeddings=[q_emb], n_results=top_k,
                  include=["documents", "metadatas", "distances"])
    where = build_where(**filters)
    if where:
        kwargs["where"] = where
    try:
        res = coll.query(**kwargs)
    except Exception:
        return []
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    return [{"text": d, "meta": m or {}} for d, m in zip(docs, metas)]


def load_few_shot():
    p = BASE / "data" / "few_shot.jsonl"
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def format_context(chunks, lms_context=""):
    lines = []
    for c in chunks:
        m = c["meta"]
        src = m.get("source", "unknown")
        cid = m.get("chunk_id", 0)
        lines.append("[Источник: " + src + "#" + str(cid) + "] " + c["text"])
    if lms_context:
        lines.append(lms_context)
    return "\n\n".join(lines)


def answer_question(question, level="начинающий", top_k=None, lms_context="", **filters):
    chunks = retrieve(question, top_k=top_k, **filters)
    context = format_context(chunks, lms_context)
    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(level=level)}]
    for fs in load_few_shot():
        messages.append({"role": "user", "content": fs.get("user", "")})
        prefix = "" if fs.get("type") == "good" else "[НЕПРАВИЛЬНЫЙ ОТВЕТ — так нельзя] "
        messages.append({"role": "assistant", "content": prefix + fs.get("answer", "")})
    user_msg = "Контекст:\n" + context + "\n\nВопрос студента:\n" + question
    messages.append({"role": "user", "content": user_msg})
    resp = client.chat.completions.create(model=CHAT_MODEL, messages=messages, temperature=0.2)
    return resp.choices[0].message.content, chunks
