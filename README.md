# Fran Calheira · TikTok Shop Studio

Pipeline completo de **automação criativa, edição de vídeo, calendário inteligente (4–6/dia) e entrega para o celular** focado em **TikTok Shop Brasil (Moda Feminina / Afiliada)** — operando **100% com Gemini Neon via Antigravity (US\$ 0 de custo extra de API)**.

---

## Como o Sistema Funciona (Fluxo Ponta a Ponta)

1. **Ingestão do Google Drive (`services/drive_sync.py`):** lê a pasta raiz (1 subpasta = 1 peça de roupa), deduplica arquivos pelo `drive_file_id` (nunca sobrescreve nomes repetidos como `IMG_2397.MOV`), e funciona tanto com **link público** quanto com **Google Drive OAuth / Service Account**.
2. **Preparo Local Grátis (`services/preparer.py` + `transcriber.py`):**
   - `ffprobe` identifica resolução, rotação e **HDR de iPhone** (HLG / Dolby Vision).
   - `faster-whisper` local transcreve a fala em PT-BR **palavra por palavra** e detecta silêncios.
   - Gera **storyboards visuais 4×3 com timestamp exato em cada frame** (`data/work/storyboards/`) para o **Gemini Neon** assistir os takes e agrupar looks (inclusive em pastas grandes como `Silva Braz`).
3. **Cérebro Criativo — Gemini Neon no Antigravity (`skills/tiktok-shop-producer/SKILL.md`):**
   - Você manda o link da pasta do Drive no Antigravity (na nuvem ou no PC).
   - O Gemini Neon inspeciona os storyboards + transcrições + [`PLAYBOOK_TIKTOK_SHOP_MODA_BR.md`](docs/PLAYBOOK_TIKTOK_SHOP_MODA_BR.md) + resumo do **Feedback Loop** (`analytics_summary.json`), pesquisa os **áudios em alta da semana** e gera `edit_plan.json` com **3 a 4 variações reais anti-repetição por peça**.
4. **Motor FFmpeg + Pillow Estilo D (`services/editor.py` + `fran_graphics.py` + `subtitles.py`):**
   - Renderiza em `1080×1920`, `30fps`, `H.264 High 4.1`, conversão **HDR → SDR Rec.709** + curva limpa que preserva os pretos.
   - Identidade visual oficial da Fran (adaptada de `analise-conteudos`): **Gancho Estilo 2** (`Great Vibes` + `Montserrat 800`), **Destaques Estilo D** (`Montserrat 800` + `Cormorant Garamond Itálico`), **Legendas limpas em `Montserrat 58px`** (brancas com sombra suave, sem caixas nem amarelo), **Seta Laranja `#FF7A1A` animada apontando para o carrinho**, **velocidade 1,2x nos falados**, **regra automática de calças** (`y=880`, sem zoom) e **quadro congelado final de 1,0s**.
   - Áudio inteligente: **voz limpa (`loudnorm -14 LUFS`) sem trilha** nos vídeos falados e **mudo sem ruído ambiente** nos visuais (recebendo música oficial via CreatOK).
5. **Painel Web de Revisão em Lote (`frontend/`):** preview vertical 9:16 com **botão de overlay das Safe Zones**, edição rápida de hook/legenda/hashtags/cortes, re-render em 1 clique e aprovação em lote.
6. **Calendário Inteligente (4–6/dia) & Entrega Segura pro Celular:**
   - Distribui automaticamente nos horários de pico de moda no Brasil (`America/Sao_Paulo`), intercalando formatos e garantindo **mínimo 36h entre variações da mesma peça** (evita penalidade de conteúdo repetitivo).
   - Entrega & Publicação por **4 canais 100% seguros (zero ban/shadowban)**:
     - **CreatOK Official TikTok Shop Publisher (`@creatok/cli`):** publicação e agendamento automático (até 30 dias em `BRT`) com **carrinho laranja (vitrine da Fran)** e **música oficial do TikTok Shop** nos vídeos visuais (protegendo 100% a voz nos vídeos falados!).
     - **Bot do Telegram:** dispara 10 min antes do horário com o MP4 + legenda pronta pra copiar + alertas de novos lotes do Gemini Neon.
     - **TikTok Content Posting API (Rascunhos / Inbox `video.upload`):** envia o MP4 direto para os Rascunhos do app do TikTok.
     - **Pasta `EDITADOS` (local / Google Drive):** organizada por `YYYY-MM-DD/HHhMM_peca/` com `FICHA_POSTAGEM.txt`.
7. **Módulo de Métricas & Feedback Loop:** registre views, retenção 3s, cliques no carrinho e vendas (ou importe CSV do TikTok Studio) → atualiza `data/work/analytics_summary.json`, retroalimentando as próximas direções do Gemini Neon e os pesos dos horários!

---

## Instalação Rápida

### Opção A — Rodar 24/7 em VPS Ubuntu/Debian (Recomendado)
```bash
chmod +x deploy_vps.sh
./deploy_vps.sh
```
Instala automaticamente Python, FFmpeg, fontes Lato, Node.js 20+, `@creatok/cli` e o serviço `systemd` `tiktok-shop-studio`.

### Opção B — Rodar direto no seu PC (Linux / macOS / WSL)
Pré-requisitos: **Python 3.11+** e **FFmpeg** instalados (`sudo apt install ffmpeg` no Ubuntu/WSL ou `brew install ffmpeg` no macOS).

```bash
chmod +x run.sh
./run.sh
```

Abra no navegador: **http://localhost:8000** (também acessível no celular pela mesma rede Wi-Fi usando o IP do seu PC!).

### Opção C — Docker (PC ou VPS na nuvem)
```bash
cp .env.example .env
docker compose up --build -d
```

---

## Uso no Dia a Dia com Gemini Neon (Antigravity)

Basta abrir este projeto no **Antigravity** (ou configurar uma **Automation** na sua VPS) e pedir:

> *"Processa a pasta https://drive.google.com/drive/folders/... usando a skill `tiktok-shop-producer`"*

Comandos CLI que o Gemini Neon (ou você no terminal) utiliza:

```bash
export PYTHONPATH=backend

# 1. Sincronizar novidades do Drive e listar peças pendentes
.venv/bin/python -m app.cli pending --sync

# 2. Consultar Radar de Músicas Virais BR + Biblioteca Oficial TikTok Shop
.venv/bin/python -m app.cli creatok-music

# 3. Aplicar edit_plan.json gerado pelo Gemini Neon, renderizar tudo e agendar 5/dia
.venv/bin/python -m app.cli apply-plan --plan data/work/edit_plan.json --render --schedule --posts-per-day 5

# 4. Vincular vitrine do TikTok Shop e agendar automaticamente via CreatOK (carrinho laranja + BRT)
.venv/bin/python -m app.cli creatok-products --refresh --auto-match
.venv/bin/python -m app.cli deliver --channel creatok
```

---

## Configurando as Integrações Opcionais

- **CreatOK Official TikTok Shop Publisher (Postagem Automática c/ Carrinho Laranja — Grátis até 5 contas):**
  1. Conecte a conta TikTok Shop Brasil da Fran em [creatok.ai/tiktok-shop-video-publisher](https://www.creatok.ai/tiktok-shop-video-publisher).
  2. Na VPS, autentique o CLI uma única vez: `creatok auth login --no-browser`.
  3. Valide com `PYTHONPATH=backend .venv/bin/python -m app.cli creatok-status` e `creatok-products --refresh --auto-match`.
- **Bot do Telegram (recomendado — leva 1 minuto, 100% grátis):**
  1. Fale com `@BotFather` no Telegram → `/newbot` → copie o `TELEGRAM_BOT_TOKEN`.
  2. Fale com `@userinfobot` → pegue seu `TELEGRAM_CHAT_ID`.
  3. Cole ambos na aba **Playbook & Config** do Painel Web (ou no `.env`).
- **TikTok Rascunhos API (`video.upload`):**
  1. Crie um app em [developers.tiktok.com](https://developers.tiktok.com/) adicionando o produto **Content Posting API** (escopo `video.upload` — envia para Rascunhos/Inbox).
  2. Informe `TIKTOK_CLIENT_KEY` e `TIKTOK_CLIENT_SECRET` na aba **Playbook & Config** e clique em **Conectar Rascunhos TikTok (OAuth)**.

---

## Documentação Operacional Incluída

- [`docs/PLAYBOOK_TIKTOK_SHOP_MODA_BR.md`](docs/PLAYBOOK_TIKTOK_SHOP_MODA_BR.md) — Pesquisa completa de formatos, hooks, safe zones, anti-repetição, SEO, horários BR e compliance TikTok Shop Brasil.
- [`docs/GUIA_GRAVACAO_FRAN.md`](docs/GUIA_GRAVACAO_FRAN.md) — Guia curto pronto para copiar e mandar no WhatsApp da Fran Calheira.
- [`config/playbook_rules.yaml`](config/playbook_rules.yaml) — Parâmetros técnicos de vídeo, tipografia, safe zones e grade de horários.
- [`skills/tiktok-shop-producer/SKILL.md`](skills/tiktok-shop-producer/SKILL.md) — Skill oficial do Gemini Neon para operar o fluxo completo.

---

## Testes Automatizados

```bash
.venv/bin/pytest backend/tests -v
```