#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "Setting up TalentScout environment..."

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python3 is required." >&2
  exit 1
fi

if ! command -v pip >/dev/null 2>&1; then
  echo "pip is required." >&2
  exit 1
fi

mkdir -p "$PROJECT_DIR/.streamlit"

if [ -z "${GROQ_API_KEY:-}" ]; then
  if [ -n "${1:-}" ]; then
    export GROQ_API_KEY="$1"
  else
    echo "GROQ_API_KEY not set. You can pass it as the first argument or export it before running." >&2
  fi
fi

if [ -n "${GROQ_API_KEY:-}" ]; then
  cat > "$PROJECT_DIR/.streamlit/secrets.toml" <<EOF
GROQ_API_KEY = "$GROQ_API_KEY"
EOF
  echo "Wrote .streamlit/secrets.toml"
else
  echo "Skipping secrets.toml (no GROQ_API_KEY provided)."
fi

echo "Installing Python dependencies..."
pip install -r "$PROJECT_DIR/requirements.txt"

echo "Setup complete. To run Streamlit:"
echo "  streamlit run $PROJECT_DIR/streamlit_app.py"


