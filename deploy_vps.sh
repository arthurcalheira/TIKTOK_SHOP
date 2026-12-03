#!/usr/bin/env bash
set -euo pipefail

# Instalador 24/7 para VPS Linux (Ubuntu / Debian)
# Instala dependencias do sistema (FFmpeg, Lato, Python), cria .venv e registra servico systemd.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_USER="${SUDO_USER:-$(whoami)}"
SERVICE_NAME="tiktok-shop-studio"
PORT="${APP_PORT:-8000}"

echo "============================================================"
echo "  Deploy 24/7 na VPS — Fran Calheira TikTok Shop Studio"
echo "============================================================"
echo "Diretorio: $ROOT_DIR"
echo "Usuario:   $APP_USER"
echo ""

SUDO=""
if [ "$(id -u)" -ne 0 ]; then
  SUDO="sudo"
fi

echo "[1/5] Instalando pacotes do sistema (python3, venv, ffmpeg, fontes Lato)..."
$SUDO apt-get update -qq
$SUDO apt-get install -y -qq python3 python3-venv python3-pip ffmpeg fontconfig fonts-lato fonts-dejavu-core fonts-liberation
$SUDO fc-cache -f >/dev/null 2>&1 || true

echo "[2/5] Preparando ambiente virtual .venv e dependencias Python..."
cd "$ROOT_DIR"
if [ ! -x ".venv/bin/python" ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -r backend/requirements.txt -q

echo "[3/5] Garantindo arquivo .env..."
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "  -> .env criado a partir de .env.example."
  echo "  -> DICA DE SEGURANCA: edite .env e defina PANEL_PASSWORD=sua_senha_forte"
fi

echo "[4/5] Configurando servico systemd ($SERVICE_NAME) para rodar 24/7..."
$SUDO tee "/etc/systemd/system/${SERVICE_NAME}.service" >/dev/null <<EOF
[Unit]
Description=Fran Calheira - TikTok Shop Studio
After=network.target

[Service]
Type=simple
User=${APP_USER}
WorkingDirectory=${ROOT_DIR}
Environment=PYTHONPATH=${ROOT_DIR}/backend
EnvironmentFile=-${ROOT_DIR}/.env
ExecStart=${ROOT_DIR}/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

echo "[5/5] Iniciando e habilitando servico no boot..."
$SUDO systemctl daemon-reload
$SUDO systemctl enable "${SERVICE_NAME}"
$SUDO systemctl restart "${SERVICE_NAME}"

sleep 2
$SUDO systemctl --no-pager -l status "${SERVICE_NAME}" | head -n 15 || true

PUBLIC_IP="$(curl -s --max-time 4 https://api.ipify.org || hostname -I | awk '{print $1}')"
echo ""
echo "============================================================"
echo "  PRONTO! Rodando 24/7 na sua VPS!"
echo "  Acesse: http://${PUBLIC_IP}:${PORT}"
echo "  (Se o firewall UFW estiver ativo: sudo ufw allow ${PORT}/tcp)"
echo "  Logs:   sudo journalctl -u ${SERVICE_NAME} -f"
echo "============================================================"
