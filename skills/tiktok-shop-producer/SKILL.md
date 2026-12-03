---
name: tiktok-shop-producer
description: Produz, dirige cortes, gera variações anti-repetição, renderiza e agenda vídeos de moda feminina do TikTok Shop Brasil (Fran Calheira) usando 100% Gemini Neon no Antigravity — sem API paga. Use sempre que o usuário enviar um link de pasta do Google Drive ou pedir para processar, editar, re-planejar ou agendar novas peças de roupa.
---

# Skill: Produtor Criativo TikTok Shop (Gemini Neon)

Esta skill transforma o **Gemini Neon (via Antigravity — na nuvem ou no PC)** no diretor de edição e estrategista de conversão da conta da **Fran Calheira** no TikTok Shop Brasil, operando o pipeline do repositório `TIKTOK_SHOP` com **custo zero de API externa**.

## Pré-requisitos do Workspace

Certifique-se de rodar os comandos a partir de `backend/` (ou definindo `PYTHONPATH=backend`) com o ambiente Python do projeto ativado e `ffmpeg` instalado.

## Modo Rotina Automática (Antigravity Automation / "processa tudo de novo")

Quando esta skill for acionada por uma **Automation agendada** (ou quando o usuário disser *"processa tudo de novo"* / *"processa as peças pendentes"*):

1. Rode primeiro:
   ```bash
   PYTHONPATH=backend .venv/bin/python -m app.cli pending --sync
   ```
2. Se `pending_count == 0`, encerre imediatamente respondendo que não há peças novas pendentes (não renderize nem duplique nada).
3. Se `pending_count > 0`, siga os Passos 2, 3, 4 e 5 abaixo **apenas para as peças listadas em `pending_pieces`**.
4. No Passo 5, verifique `creatok-status`: se o CreatOK estiver autenticado, rode `creatok-products --refresh --auto-match` e agende automaticamente no TikTok Shop Brasil (com carrinho laranja + música oficial nos vídeos visuais + fuso BRT) com `deliver --channel creatok`.
5. Ao finalizar, envie um resumo automático no Telegram do usuário:
   ```bash
   PYTHONPATH=backend .venv/bin/python -m app.cli notify-telegram --message "🎬 Lote automático do Gemini Neon concluído! X novos vídeos renderizados, Y agendados no TikTok Shop com carrinho via CreatOK. Confira no painel!"
   ```

## Fluxo Completo (Passo a Passo)

### Passo 1 — Ingestão do Google Drive e Preparo Local
Execute a ingestão da pasta compartilhada do Google Drive (suporta link público ou credencial OAuth) e o preparo local gratuito (`ffprobe`, detecção HDR, `faster-whisper` palavra-por-palavra, detecção de silêncios e geração de **storyboards visuais 4×3 com timestamps**):

```bash
PYTHONPATH=backend .venv/bin/python -m app.cli ingest --drive-url "<LINK_DA_PASTA_DRIVE>" --prepare
```

*(Se o usuário pedir para processar apenas uma peça específica, use `--piece "<nome>"`.)*

Ao final, o comando imprime os caminhos de:
- `data/work/manifest.json` — lista de peças, arquivos `.MOV`/`.JPG`, durações, flags HDR, se possui fala (`has_speech`), intervalos de silêncio e transcrições palavra-por-palavra.
- `data/work/storyboards/<asset_id>.jpg` — grades visuais com **timestamp exato impresso em cada quadro** para você assistir cada vídeo sem precisar de API paga.
- `data/work/analytics_summary.json` — resumo atualizado do **Feedback Loop** (quais formatos, hooks, durações e horários mais deram views, retenção e vendas na conta da Fran até hoje).

### Passo 2 — Leitura Obrigatória de Contexto & Radar de Músicas Virais BR
Antes de escrever o plano de edição:
1. Leia `docs/PLAYBOOK_TIKTOK_SHOP_MODA_BR.md` e `config/playbook_rules.yaml`.
2. Leia `data/work/manifest.json` e `data/work/analytics_summary.json`.
3. **Inspecione visualmente** os storyboards em `data/work/storyboards/*.jpg` (usando `view_file`) para identificar:
   - Qual roupa está sendo mostrada (cor, modelagem, tecido, detalhes marcantes);
   - Quais timestamps têm movimento bonito/caimento vs. momentos mortos (arrumando celular, entrando no quadro, pausa);
   - Em pastas grandes com muitos arquivos (ex: `Silva Braz`), **agrupe visualmente os clipes que pertencem ao mesmo look/peça** antes de montar variações!
4. Consulte o **Radar de Músicas Virais BR + Biblioteca Oficial do TikTok Shop**:
   ```bash
   PYTHONPATH=backend .venv/bin/python -m app.cli creatok-music
   ```
   Use as músicas em alta retornadas (e, se quiser, uma busca rápida na web) para preencher `suggested_sounds` nas variações visuais.

### Passo 3 — Direção Criativa: Escrever `edit_plan.json`
Gere um arquivo JSON (ex: `data/work/edit_plan.json`) obedecendo rigorosamente o schema `EditPlanBundle` (`backend/app/schemas.py`):

```json
{
  "generated_by": "gemini-neon-antigravity",
  "trending_sounds_researched": [
    {
      "name": "Nome do áudio / música em alta",
      "vibe": "Aesthetic fashion / transição suave",
      "search_hint": "como buscar no app do TikTok"
    }
  ],
  "variations": [
    {
      "piece_name": "Calça Aladim",
      "variation_code": "V1_PROVADOR",
      "title": "Provador real — caimento da Calça Aladim",
      "format_type": "talking_head",
      "audio_mode": "clean_voice",
      "remove_silences": true,
      "subtitles_enabled": true,
      "zoom_factor": 1.0,
      "hook_text": "Olha o caimento dessa calça aladim no corpo",
      "hook_duration_sec": 2.8,
      "overlay_phrase": null,
      "cta_text": "Deixei no carrinho laranja 👇",
      "caption": "calça aladim fluida que veste super bem e deixa o look arrumado sem esforço. deixei o link certinho aqui no carrinho 👇",
      "hashtags": ["#calcaaladim", "#modafeminina", "#tiktokshopbrasil", "#achadinhostiktokshop", "#provadorreal"],
      "product_search_hint": "Calça Aladim feminina",
      "suggested_sounds": ["Áudio aesthetic fashion (colocar em 3% de volume no app)"],
      "segments": [
        {
          "asset_id": 1,
          "start_sec": 1.2,
          "end_sec": 14.8,
          "zoom": 1.0
        },
        {
          "asset_id": 2,
          "start_sec": 0.4,
          "end_sec": 6.2,
          "zoom": 1.05
        }
      ],
      "creative_notes": "Abre direto no movimento da cintura; corta 1.2s iniciais arrumando câmera."
    }
  ]
}
```

#### Checklist Obrigatório de Qualidade Criativa (Anti-Repetição + Moda Chic):
- **Mínimo 3 variações genuinamente distintas por peça** (quando houver material suficiente) para abastecer a cadência de **4 a 6 vídeos/dia**:
  - **V1:** Melhor versão principal (`talking_head` de 21–35s se houver fala, ou `visual_tryon` completo se for silencioso).
  - **V2:** Versão curta de alcance (`visual_tryon` de 8–12s, `audio_mode: "mute_for_trending"`, começando por outro timestamp/ângulo + frase hook forte + cortes de ~1.5–2.0s).
  - **V3:** Ângulo alternativo (`detail_closeup` ou `problem_solution`, duração diferente, ordem de clipes diferente, zoom sutil `1.04–1.08`, foco em tecido/combinação/objeção).
- **Hook em 0.0s:** sempre cortar lixo inicial (ajuste de celular, silêncio, "oi gente").
- **Estética Moda Fashion / Achadinho Chic:** frases limpas, naturais, em português fluente do Brasil, sem exageros nem promessas proibidas pelo TikTok Shop.
- **Safe Zones:** hooks curtos (máx. 8–9 palavras) para caber em 2 linhas acima da zona de botões e do carrinho laranja.
- **Proteção da Voz da Fran:** vídeos `clean_voice` (falados) NUNCA recebem música da biblioteca CreatOK por cima da fala; apenas vídeos `mute_for_trending` (visuais) recebem `selected_music` automática.
- **Feedback Loop:** sempre priorize os padrões que apareceram como vencedores em `analytics_summary.json`!

### Passo 4 — Validar, Renderizar & Agendar na Grade Interna
Importe o plano, renderize os MP4s finais com FFmpeg + `.ASS` (HDR→SDR, jump cuts, legendas palavra-por-palavra, safe zones) e gere o calendário inteligente (4–6 vídeos/dia, intervalo mínimo de 36h entre variações da mesma peça):

```bash
PYTHONPATH=backend .venv/bin/python -m app.cli apply-plan --plan data/work/edit_plan.json --render --schedule --posts-per-day 5
```

### Passo 5 — Publicação / Agendamento Automático no TikTok Shop (CreatOK) & Notificação
1. Verifique se o **CreatOK CLI oficial** está autenticado na VPS:
   ```bash
   PYTHONPATH=backend .venv/bin/python -m app.cli creatok-status
   ```
2. Se `authenticated == true`:
   - Sincronize a vitrine da Fran e vincule automaticamente as peças aos produtos do carrinho:
     ```bash
     PYTHONPATH=backend .venv/bin/python -m app.cli creatok-products --refresh --auto-match
     ```
   - Envie e agende os vídeos renderizados no **TikTok Shop Brasil** (com carrinho laranja, `is_ai_generated: false`, música oficial apenas nos vídeos visuais e fuso `BRT` até 30 dias à frente):
     ```bash
     PYTHONPATH=backend .venv/bin/python -m app.cli deliver --channel creatok
     ```
   - Se alguma peça ficar em `unmatched_pieces` ou retornar erro de carrinho não vinculado, informe exatamente o nome dessa peça no resumo do Telegram para o usuário clicar 1 vez em **Vincular Carrinho** no Painel Web.
3. Também é possível exportar backup em `data/EDITADOS` ou enviar ao Telegram via `deliver --channel export` / `deliver --channel telegram`.
4. Finalize avisando no Telegram com `notify-telegram` (e responda no chat com o resumo das peças, vídeos agendados e eventuais peças pendentes de vínculo de carrinho).
