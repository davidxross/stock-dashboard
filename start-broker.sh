#!/usr/bin/env bash
set -e

cd "$(dirname "$0")/backend"

if [ ! -f .env ]; then
  echo "⚠️  No .env found in backend/. Copy .env.example and fill in your API keys."
  echo "    cp backend/.env.example backend/.env"
  exit 1
fi

if [ ! -d .venv ]; then
  echo "Creating virtual environment…"
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q -r requirements.txt

echo "Starting AI Broker backend on http://localhost:8000"
uvicorn main:app --reload --host 0.0.0.0 --port 8000
