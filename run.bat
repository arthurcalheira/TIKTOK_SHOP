@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv" (
  echo Criando ambiente virtual .venv...
  python -m venv .venv
  .venv\Scripts\python.exe -m pip install --upgrade pip -q
  .venv\Scripts\python.exe -m pip install -r backend\requirements.txt
)

if not exist ".env" (
  if exist ".env.example" (
    copy ".env.example" ".env" >nul
    echo Arquivo .env criado a partir de .env.example.
  )
)

set PYTHONPATH=%CD%\backend
echo Iniciando Fran Calheira - TikTok Shop Studio em http://localhost:8000
.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
