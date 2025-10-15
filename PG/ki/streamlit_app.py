import os
from typing import List, Dict

import streamlit as st
from dotenv import load_dotenv
import google.generativeai as genai


load_dotenv()

st.set_page_config(page_title="Groq Chat", layout="wide")

with st.sidebar:
    st.markdown("**Gemini Settings**")
    user_key = os.getenv("GEMINI_API_KEY", "")
    if user_key:
        st.success("Using GEMINI_API_KEY from environment")
    else:
        st.error("GEMINI_API_KEY not set in environment")

    model = st.selectbox(
        "Model",
        [
            "gemini-2.5-pro",
            "gemini-1.5-pro",
            "gemini-1.5-flash",
        ],
        index=0,
    )

    temperature = st.slider("Temperature", 0.0, 1.0, 0.3, 0.1)
    max_tokens = st.number_input("Max tokens", min_value=64, max_value=4096, value=1024, step=64)

st.title("Professional Groq Chat")

with st.expander("System prompt"):
    system_prompt = st.text_area(
        "Optional system message",
        value="You are a concise, helpful assistant.",
        height=100,
    )

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    label = "You" if msg["role"] == "user" else "TalentScout"
    with st.chat_message(msg["role"]):
        st.markdown(f"**{label}:** {msg['content']}")

prompt = st.chat_input("Type your message and press Enter")

if prompt is not None:
    if not user_key:
        st.warning("GEMINI_API_KEY is not set in the environment.")
        st.stop()

    genai.configure(api_key=user_key)
    client = genai.GenerativeModel(model_name=model, system_instruction=system_prompt or None)

    # Convert chat history to Gemini's Content format
    def to_gemini_contents(history: List[Dict[str, str]], new_user_text: str) -> List[Dict]:
        contents: List[Dict] = []
        for m in history:
            role = "user" if m.get("role") == "user" else "model"
            contents.append({"role": role, "parts": [{"text": m.get("content", "")} ]})
        contents.append({"role": "user", "parts": [{"text": new_user_text}]})
        return contents

    contents = to_gemini_contents(st.session_state.messages, prompt)

    with st.chat_message("user"):
        st.markdown(f"**You:** {prompt}")

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_text = ""
        try:
            # Gemini streaming via generate_content with stream=True
            stream = client.generate_content(
                contents,
                generation_config={
                    "temperature": float(temperature),
                    "max_output_tokens": int(max_tokens),
                },
                stream=True,
            )
            for chunk in stream:
                if hasattr(chunk, "text") and chunk.text:
                    full_text += chunk.text
                    placeholder.markdown(f"**TalentScout:** {full_text}")
        except Exception as e:
            st.error(f"Request failed: {e}")
            st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.messages.append({"role": "assistant", "content": full_text})

col1, col2 = st.columns([1, 1])
with col1:
    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()
with col2:
    pass
