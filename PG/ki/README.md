# TalentScout Hiring Assistant (Groq + Streamlit)

A professional chatbot for initial candidate screening at "TalentScout" built with Python, Streamlit, and Groq LLMs. It gathers candidate info, captures a tech stack, generates tailored technical questions, maintains context, and concludes the conversation gracefully.

## Features
- Clean Streamlit UI with chat experience
- Greets candidates, explains purpose, and handles exit keywords
- Collects: Full Name, Email, Phone, Years of Experience, Desired Position, Location, Tech Stack
- Generates 3–5 technical questions based on declared tech stack
- Context-aware flow and simple fallback prompts
- Stores candidate data locally as JSON with anonymization helpers

## Requirements
- Python 3.10+
- A Groq API key (`GROQ_API_KEY`)

## Quickstart
```bash
cd /Users/siv3sh/Desktop/KIDU/ki
python3 -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
streamlit run streamlit_app.py
```
Open `http://localhost:8501` and paste your `GROQ_API_KEY` in the sidebar. Default model is `mixtral-8x7b-32768` (changeable in UI).

## Project Structure
- `app.py`: Original interview UI (OpenAI-style flow)
- `streamlit_app.py`: Professional Groq chat UI with streaming
- `chatbot.py`: Hiring assistant logic (Groq SDK)
- `data_handler.py`: Save/load/anonymize candidate data
- `system_prompts.py`: System and helper prompts
- `test_chatbot.py`: Basic tests

## Prompt Design
- System prompt sets professional hiring assistant persona and boundaries
- Stage prompts collect required fields with validation
- Question generation prompt crafts 3–5 tailored questions from the tech stack
- Fallback prompts for invalid inputs and off-topic redirection

## Data Privacy
- Stores candidate data under `data/candidates/` as JSON
- Includes anonymization helpers for name, email, phone
- Do not commit real keys or PII

## Deployment
- Local run supported
- For cloud deploy (bonus), set env var `GROQ_API_KEY` and run `streamlit run streamlit_app.py` on your host

## Demo
- Record a short Loom video walking through greeting, data capture, tech stack, generated questions, and graceful exit

## Challenges & Solutions
- Model integration: moved from OpenAI to Groq SDK
- Streaming responses: implemented token streaming in Streamlit
- Robust parsing: fallback default questions when parsing fails

## License
For assignment/demo use.
