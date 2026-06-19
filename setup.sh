#!/bin/bash
set -e

echo "=== WeatherWise AI Agent Setup ==="

# 1. Copy .env
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Created .env from .env.example — fill in your API keys!"
else
    echo "⚠️  .env already exists, skipping."
fi

# 2. Virtual env
if [ ! -d .venv ]; then
    python3 -m venv .venv
    echo "✅ Created virtual environment at .venv"
fi

source .venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✅ Dependencies installed."

# 3. Redis check
if command -v redis-cli &>/dev/null && redis-cli ping &>/dev/null; then
    echo "✅ Redis is running."
else
    echo "⚠️  Redis not detected. Start it with: docker run -d -p 6379:6379 redis:7-alpine"
fi

echo ""
echo "=== To run locally ==="
echo "  source .venv/bin/activate"
echo "  # Terminal 1 — API server:"
echo "  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "  # Terminal 2 — Streamlit UI:"
echo "  streamlit run streamlit_app.py"
echo ""
echo "=== To run with Docker ==="
echo "  docker compose up --build"
echo ""
echo "=== To run tests ==="
echo "  pytest"
