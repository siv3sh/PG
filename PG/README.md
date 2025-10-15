TalentScout – AI Hiring Assistant (CLI)

Overview
TalentScout is a simple, stateful CLI chatbot for initial candidate screening. It collects candidate information step-by-step and generates short technical questions based on the candidate's tech stack.

Features
- Guided, one-question-at-a-time flow
- Remembers previously collected info
- Fallback for unclear inputs
- Generates 3–5 concise technical questions per technology in the tech stack
- Graceful exit on "bye", "quit", "done", or "exit"

Quick Start
1) Ensure you have Python 3.9+ installed.
2) (Optional) Create and activate a virtual environment.
3) Install dependencies:
```bash
pip install -r requirements.txt
```
4) Run the CLI:

```bash
python -m talent_scout.cli
```

Usage
- Follow on-screen prompts. The assistant will ask questions in this order:
  1. Full Name
  2. Email Address
  3. Phone Number
  4. Years of Experience
  5. Desired Position(s)
  6. Current Location
  7. Tech Stack (languages, frameworks, databases, tools)

- After tech stack is collected, TalentScout will generate 3–5 technical questions for each technology.
- Type "bye", "quit", "done", or "exit" at any time to end the session.

Project Structure
```text
talent_scout/
  __init__.py
  engine.py    # Conversation state machine
  cli.py       # CLI runner
streamlit_app.py
.streamlit/
  secrets.toml
README.md
```

Notes
- This sample is intentionally minimal and uses only the Python standard library.
- You can integrate the `TalentScoutEngine` into a web or chat UI by adapting the `ask`/`reply` loop.

Run Streamlit UI
```bash
streamlit run streamlit_app.py
```

Configuration
- Add your Groq API key to `.streamlit/secrets.toml` as `GROQ_API_KEY = "your_key"`.
- The current app does not require the key for local operation.

LangGraph Engine with GROQ
- The app now uses a LangGraph-based conversation engine with `ChatGroq` to maintain context across turns and generate responses.
- Messages are kept in session memory; conversation flows continuously without repeating the greeting each time.

Environment Setup Script
```bash
bash setup.sh <optional_GROQ_API_KEY>
```
- Creates `.streamlit/secrets.toml` with `GROQ_API_KEY` if provided or present in env.
- Installs dependencies from `requirements.txt`.


