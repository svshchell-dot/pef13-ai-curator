import hashlib, os, time
from dotenv import load_dotenv
import pandas as pd
import streamlit as st

load_dotenv()

from rag import answer_question
from analytics import log_query, fetch_all, summary
import lms_stub

st.set_page_config(page_title="ИИ-куратор PEcf13", layout="wide")
st.title("ИИ-куратор образовательной платформы")
st.caption("Учебный проект PEcf13. Только тестовые/вымышленные данные. Куратор не выставляет оценки и не меняет расписание.")

with st.sidebar:
    st.header("Настройки")
    level = st.selectbox("Уровень", ["начинающий", "продвинутый"])
    module = st.selectbox("Модуль (фильтр)", ["", "Модуль 1", "Модуль 2", "Модуль 3", "Общее"])
    resource_type = st.selectbox("Тип ресурса", ["", "лекция", "FAQ"])
    top_k = st.slider("TOP_K", 1, 10, 5)
    if st.button("Очистить чат"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []

tab_chat, tab_analytics = st.tabs(["Чат", "Аналитика"])

with tab_chat:
    for m in st.session_state.messages:
        st.chat_message(m["role"]).write(m["content"])
    q = st.chat_input("Задайте вопрос куратору...")
    if q:
        st.session_state.messages.append({"role": "user", "content": q})
        st.chat_message("user").write(q)
        t0 = time.time()
        lms_ctx = lms_stub.search_lms(q)
        try:
            ans, chunks = answer_question(
                q, level=level, top_k=top_k,
                lms_context=lms_ctx,
                module=module or None,
                resource_type=resource_type or None,
            )
        except Exception as e:
            ans = "Ошибка: " + str(e)
            chunks = []
        latency = int((time.time() - t0) * 1000)
        st.chat_message("assistant").write(ans)
        st.session_state.messages.append({"role": "assistant", "content": ans})
        sources = [str(c["meta"].get("source", "")) + "#" + str(c["meta"].get("chunk_id", "")) for c in chunks]
        anon_id = hashlib.sha256(st.session_state.get("uid", "demo").encode()).hexdigest()[:12]
        low = ans.lower()
        needs_human = 1 if ("нет точного ответа" in low or "обратитесь к преподавателю" in low or "обращайтесь к преподавателю" in low) else 0
        log_query(anon_id, q, ans, level, module, "", resource_type, sources, latency, False, needs_human)

with tab_analytics:
    df = fetch_all()
    s = summary(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Запросов", s["total"])
    c2.metric("Отказы/эскалация", s["needs_human"])
    c3.metric("Cache hit", s["cache_hit"])
    c4.metric("Ср. latency, мс", s["avg_latency"])
    if len(df) > 0:
        st.subheader("Запросы по уровням")
        st.bar_chart(df.groupby("level").size())
        st.subheader("Запросы по модулям (фильтр)")
        df["module_label"] = df["module"].replace("", "без фильтра")
        st.bar_chart(df.groupby("module_label").size())
        st.subheader("Последние запросы")
        st.dataframe(df[["ts", "level", "question", "needs_human", "latency_ms"]].head(20), use_container_width=True)
    else:
        st.info("Пока нет запросов. Задайте вопрос в чате.")
