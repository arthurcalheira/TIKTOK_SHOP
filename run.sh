#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [ ! -d ".venv" ]; then
  echo "Criando ambiente virtual .venv..."
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip -q
  .venv/bin/pip install -r backend/requirements.txt
fi

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "Arquivo .env criado a partir de .env.example."
fi

export PYTHONPATH="$ROOT_DIR/backend"
echo "Iniciando Fran Calheira · TikTok Shop Studio em http://localhost:${APP_PORT:-8000}"
exec .venv/bin/uvicorn app.main:app --host "${APP_HOST:-0.0.0.0}" --port "${APP_PORT:-8000}" --reload
