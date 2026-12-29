import json, os, sqlite3, datetime
from pathlib import Path
import pandas as pd

DB = os.getenv("ANALYTICS_DB", "./analytics.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS queries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT,
  anon_user_id TEXT,
  question TEXT,
  answer TEXT,
  level TEXT,
  module TEXT,
  topic TEXT,
  resource_type TEXT,
  sources TEXT,
  latency_ms INTEGER,
  cache_hit INTEGER,
  needs_human INTEGER
);
"""


def _conn():
    conn = sqlite3.connect(DB)
    conn.execute(SCHEMA)
    return conn


def log_query(anon_user_id, question, answer, level, module="", topic="",
              resource_type="", sources=None, latency_ms=0,
              cache_hit=False, needs_human=False):
    conn = _conn()
    conn.execute(
        "INSERT INTO queries (ts, anon_user_id, question, answer, level, module, topic, resource_type, sources, latency_ms, cache_hit, needs_human) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            datetime.datetime.utcnow().isoformat(),
            anon_user_id or "",
            question or "",
            answer or "",
            level or "",
            module or "",
            topic or "",
            resource_type or "",
            json.dumps(sources or [], ensure_ascii=False),
            int(latency_ms or 0),
            int(bool(cache_hit)),
            int(bool(needs_human)),
        ),
    )
    conn.commit()
    conn.close()


def fetch_all():
    conn = _conn()
    df = pd.read_sql("SELECT * FROM queries ORDER BY id DESC", conn)
    conn.close()
    return df


def summary(df=None):
    if df is None:
        df = fetch_all()
    n = len(df)
    if n == 0:
        return {"total": 0, "needs_human": 0, "cache_hit": 0, "avg_latency": 0}
    return {
        "total": int(n),
        "needs_human": int(df["needs_human"].sum()),
        "cache_hit": int(df["cache_hit"].sum()),
        "avg_latency": int(df["latency_ms"].mean()),
    }
