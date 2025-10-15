from __future__ import annotations

import os
import textwrap

import streamlit as st
from dotenv import load_dotenv

from talent_scout.engine import TalentScoutEngine
from talent_scout.graph_engine import make_graph, ChatState


load_dotenv()
st.set_page_config(page_title="TalentScout – AI Hiring Assistant", layout="centered")


def get_graph():
    if "graph" not in st.session_state:
        groq_key = st.secrets.get("GROQ_API_KEY", "") or os.environ.get("GROQ_API_KEY", "")
        model_name = os.environ.get("GROQ_MODEL", "llama-3.1-8b-instant")
        st.session_state.graph = make_graph(groq_api_key=groq_key, model_name=model_name)
    return st.session_state.graph


def init_history():
    if "history" not in st.session_state:
        st.session_state.history = []  # list[tuple[str, str]] of (role, content)


def append(role: str, content: str) -> None:
    st.session_state.history.append((role, content))


def reset_conversation():
    st.session_state.history = []
    if "thread" in st.session_state:
        del st.session_state.thread
    # Kick off with initial assistant message via graph
    graph = get_graph()
    state = {"messages": [{"role": "user", "content": "start"}]}
    result = graph.invoke(state, config={"configurable": {"thread_id": "default"}})
    last = result["messages"][-1]["content"] if result.get("messages") else "Hi! I’m TalentScout, your virtual hiring assistant. May I know your full name, please?"
    append("assistant", last)


def main():
    st.title("TalentScout – AI Hiring Assistant")
    st.caption(
        "Professional candidate screening assistant. Answers are collected step-by-step and used to generate technical questions based on the candidate's tech stack."
    )

    init_history()
    graph = get_graph()

    # Configure (optional) Groq API key via secrets
    groq_key = st.secrets.get("GROQ_API_KEY", "") or os.environ.get("GROQ_API_KEY", "")

    with st.sidebar:
        st.subheader("Session Controls")
        st.button("Start New Session", on_click=reset_conversation, use_container_width=True)
        st.divider()
        st.subheader("Configuration")
        if groq_key:
            st.write("Groq API key detected in secrets.")
        else:
            st.write(
                textwrap.dedent(
                    """
                    To configure Groq, add `GROQ_API_KEY` to `.streamlit/secrets.toml`.
                    The current app runs fully offline and does not require it.
                    """
                ).strip()
            )

    # Bootstrap first assistant message if needed
    if not st.session_state.history:
        reset_conversation()

    # Render transcript
    for role, content in st.session_state.history:
        if role == "assistant":
            st.markdown(f"**TalentScout:** {content}")
        else:
            st.markdown(f"**You:** {content}")

    # Input area
    with st.form(key="input_form", clear_on_submit=True):
        user_input = st.text_input("Your response")
        submitted = st.form_submit_button("Send")

    if submitted:
        user_text = user_input.strip()
        if user_text:
            append("user", user_text)
            # Continue conversation via graph
            state = {"messages": [{"role": "user", "content": user_text}]}
            result = graph.invoke(state, config={"configurable": {"thread_id": "default"}})
            last = result["messages"][-1]["content"]
            append("assistant", last)
            st.rerun()


if __name__ == "__main__":
    main()



