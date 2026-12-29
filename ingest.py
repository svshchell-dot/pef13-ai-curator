import json, os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
import chromadb

load_dotenv()
BASE = Path(__file__).resolve().parent
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"), base_url=os.getenv("OPENAI_BASE_URL"))
EMB_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
COLL = os.getenv("COLLECTION_NAME", "course_kb")
cdir = os.getenv("CHROMA_DIR", "./chroma_db")
cdir = cdir if os.path.isabs(cdir) else str(BASE / cdir.lstrip("./"))
chroma = chromadb.PersistentClient(path=cdir)


def chunk_text(text, size=700, overlap=100):
    chunks, start, n = [], 0, len(text)
    while start < n:
        end = min(start + size, n)
        chunks.append(text[start:end].strip())
        if end == n:
            break
        start = end - overlap
    return [c for c in chunks if c]


def main():
    coll = chroma.get_or_create_collection(name=COLL, metadata={"hnsw:space": "cosine"})
    manifest = json.loads((BASE / "data/kb/manifest.json").read_text(encoding="utf-8"))
    total = 0
    for item in manifest:
        src = item["source"]
        text = (BASE / "data/kb" / item["file"]).read_text(encoding="utf-8")
        chunks = chunk_text(text)
        embs = client.embeddings.create(model=EMB_MODEL, input=chunks).data
        n = len(chunks)
        coll.upsert(
            ids=[src + "#" + str(i) for i in range(n)],
            documents=chunks,
            embeddings=[e.embedding for e in embs],
            metadatas=[{
                "source": src, "module": item.get("module", ""),
                "topic": item.get("topic", ""), "resource_type": item.get("resource_type", ""),
                "level": item.get("level", "любой"), "chunk_id": i
            } for i in range(n)],
        )
        total += n
        print(src, ":", n, "chunks")
    print("TOTAL chunks:", total, "| collection.count():", coll.count())


if __name__ == "__main__":
    main()
