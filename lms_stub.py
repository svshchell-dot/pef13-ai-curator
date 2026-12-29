import csv, json, os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
BASE = Path(__file__).resolve().parent
SCHED = os.getenv("LMS_SCHEDULE", "./data/lms/schedule.csv")
ASSIGN = os.getenv("LMS_ASSIGNMENTS", "./data/lms/assignments.json")


def _abs(p):
    return p if os.path.isabs(p) else str(BASE / p.lstrip("./"))


def load_schedule():
    with open(_abs(SCHED), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_assignments():
    return json.loads(Path(_abs(ASSIGN)).read_text(encoding="utf-8"))


def search_lms(query):
    q = (query or "").lower()
    lines = []
    if any(w in q for w in ["дедлайн", "срок", "сдать", "когда", "дата"]):
        for row in load_schedule():
            lines.append("[Источник: schedule.csv#" + row["id"] + "] " + row["module"] + " — " + row["event"] + " — дедлайн " + row["deadline"])
    if any(w in q for w in ["задание", "практика", "проект", "что сдать"]):
        for a in load_assignments():
            lines.append("[Источник: assignments.json#" + a["id"] + "] " + a["module"] + " — " + a["title"] + " — дедлайн " + a["deadline"] + " — сложность: " + a.get("difficulty", ""))
    return "\n".join(lines[:8])


def list_topics():
    mods = sorted({r["module"] for r in load_schedule()})
    return mods
