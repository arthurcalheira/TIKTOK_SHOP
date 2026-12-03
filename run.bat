@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo   Fran Calheira - TikTok Shop Studio (Windows Launcher)
echo ============================================================
echo.

:: 1. Encontrar um Python real (evita o atalho vazio da Microsoft Store)
set "PY_CMD="
for %%P in ("py -3.12" "py -3" "python") do (
  if not defined PY_CMD (
    %%~P -c "import sys; assert sys.version_info >= (3, 11)" >nul 2>&1
    if !errorlevel! equ 0 set "PY_CMD=%%~P"
  )
)

if not defined PY_CMD (
  echo [ERRO] Python 3.11+ nao encontrado no PATH do Windows.
  echo.
  echo Para instalar, abra o PowerShell e rode:
  echo   winget install Python.Python.3.12
  echo Depois FECHE e ABRA novamente o terminal e rode run.bat.
  echo.
  pause
  exit /b 1
)

echo [OK] Python detectado: %PY_CMD%

:: 2. Verificar FFmpeg (aviso amigavel se faltar)
where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo [AVISO] FFmpeg nao encontrado no PATH.
  echo         O painel vai abrir, mas para renderizar videos instale com:
  echo         winget install Gyan.FFmpeg
  echo         ^(depois feche e reabra o terminal^)
  echo.
) else (
  echo [OK] FFmpeg detectado.
)

:: 3. Criar .venv se nao existir ou estiver incompleta
if not exist ".venv\Scripts\python.exe" (
  echo.
  echo Criando ambiente virtual .venv...
  %PY_CMD% -m venv .venv
  if errorlevel 1 (
    echo [ERRO] Falha ao criar .venv.
    pause
    exit /b 1
  )
)

:: 4. Garantir dependencias instaladas (mesmo se uma instalacao anterior caiu no meio)
.venv\Scripts\python.exe -c "import fastapi, uvicorn, gdown, yaml" >nul 2>&1
if errorlevel 1 (
  echo.
  echo Instalando dependencias Python ^(pode levar 1-3 minutos na 1a vez^)...
  .venv\Scripts\python.exe -m pip install --upgrade pip
  .venv\Scripts\python.exe -m pip install -r backend\requirements.txt
  if errorlevel 1 (
    echo.
    echo [ERRO] Falha ao instalar dependencias. Copie a mensagem acima e me mande!
    pause
    exit /b 1
  )
)

if not exist ".env" (
  if exist ".env.example" (
    copy ".env.example" ".env" >nul
    echo [OK] Arquivo .env criado a partir de .env.example.
  )
)

set "PYTHONPATH=%CD%\backend"
echo.
echo [OK] Iniciando Fran Calheira - TikTok Shop Studio...
echo      Abra no navegador: http://localhost:8000
echo      ^(Mantenha esta janela aberta enquanto usa o painel; Ctrl+C para parar^)
echo.

.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
if errorlevel 1 (
  echo.
  echo [ERRO] O servidor parou com erro. Veja a mensagem acima.
)

echo.
pause
