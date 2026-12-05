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
   - **Pastas com Múltiplas Peças (ex.: `Silva Braz`):** se uma mesma pasta do Drive contiver roupas diferentes (cada uma com produto diferente no carrinho do TikTok Shop!), **NÃO misture todas em uma peça só**. Em vez disso:
     1. Inspecione todos os storyboards da pasta e agrupe os `asset_id` por roupa/look distinto.
     2. Salve um arquivo `data/work/split_<slug>.json`:
        ```json
        {
          "groups": [
            { "piece_name": "Silvia Braz - Vestido Midi Bege", "asset_ids": [12, 13, 14] },
            { "piece_name": "Silvia Braz - Conjunto Linho Off-White", "asset_ids": [15, 16] }
          ]
        }
        ```
     3. Rode o divisor oficial (move os assets no banco sem precisar mexer no Google Drive, limpa variações antigas misturadas, e protege contra re-duplicação em syncs futuros):
        ```bash
        PYTHONPATH=backend .venv/bin/python -m app.cli split-piece --piece "Silva Braz" --plan data/work/split_silva_braz.json
        ```
     4. Em seguida, planeje e renderize variações separadas para **cada peça filha criada**, assim cada look ganha seu próprio **carrinho laranja** individual no painel!
   - **Vídeo único com 2+ peças diferentes no mesmo arquivo (ex.: 2 calças no mesmo `.MOV`):** inspecione o storyboard para achar o segundo exato da troca de peça, salve `data/work/split_asset_<id>.json` com `{"parts": [{"piece_name": "Calça A", "start_sec": 0.0, "end_sec": 18.5}, {"piece_name": "Calça B", "start_sec": 19.0, "end_sec": 42.0}]}` e rode:
     ```bash
     PYTHONPATH=backend .venv/bin/python -m app.cli split-asset --asset-id <ID> --plan data/work/split_asset_<id>.json
     ```
     Ele corta o vídeo fisicamente em arquivos separados, já gera storyboard/transcrição de cada metade e cria peças independentes com carrinhos separados!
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
      "hook_text": "parece loja cara | CALÇA ALADIM | tecido fluido no corpo",
      "hook_duration_sec": 3.0,
      "overlay_phrase": null,
      "cta_text": "clica aqui no | CARRINHO LARANJA",
      "caption": "calça aladim fluida que veste super bem e deixa o look arrumado sem esforço. deixei o link certinho aqui no carrinho 👇",
      "hashtags": ["#calcaaladim", "#modafeminina", "#tiktokshopbrasil", "#achadinhostiktokshop", "#provadorreal"],
      "product_search_hint": "Calça Aladim feminina",
      "suggested_sounds": ["Voz limpa da Fran (sem música por cima)"],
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
          "zoom": 1.0
        }
      ],
      "creative_notes": "Abre direto na fala/movimento; velocidade 1.2x automática nos falados; sem zoom por ser calça."
    }
  ]
}
```

#### Checklist Obrigatório de Qualidade Criativa (Padrão Oficial da Fran — `analise-conteudos` + Anti-Repetição):
- **Identidade Visual Estilo D + Gancho Estilo 2 da Fran (já aplicado automaticamente pelo motor FFmpeg/Pillow):**
  - **Gancho (`hook_text`):** escreva no formato `"frase cursiva | DESTAQUE EM CAIXA ALTA | apoio opcional"` (ex.: `"parece loja cara | VESTIDO PRETO | caimento impecável"`). O motor renderiza a 1ª linha em **Great Vibes**, a 2ª em **Montserrat 800** caixa alta com espaçamento largo e a 3ª em **Montserrat 600** — tudo **branco com sombra suave, sem caixa atrás**!
  - **Posição do Gancho (`hook_position` — REGRA VISUAL OBRIGATÓRIA):** ao inspecionar os storyboards com `view_file`, observe como o vídeo foi gravado:
    - **Gravado em frente a um espelho com o celular na mão** → defina **`"hook_position": "center"`** (o gancho fica centralizado no meio da tela!).
    - **Gravado no tripé / celular apoiado** → defina **`"hook_position": "top"`** (gancho no topo da tela, posição padrão).
  - **Destaque visual (`overlay_phrase`, nos vídeos visuais):** escreva no formato `"FATO EM CAIXA ALTA | linha de apoio itálica"` (ex.: `"MODELAGEM E TECIDO PREMIUM | ajusta super bem no corpo"` — renderizado em **Montserrat 800 + Cormorant Garamond Itálico 700**). Só fatos reais (tecido, caimento, forro, elastano, bolso).
  - **CTA TikTok Shop (`cta_text`):** escreva no formato `"linha itálica | CARRINHO LARANJA"` (ex.: `"clica aqui no | CARRINHO LARANJA"` ou `"a calça está no | CARRINHO LARANJA"`). O motor desenha a **seta laranja `#FF7A1A` animada balançando** direto para o carrinho laranja no canto inferior esquerdo + ícone de carrinho! **NUNCA usar "Comenta QUERO" nem cupom de desconto na tela no TikTok Shop.**
  - **Legendas (vídeos falados):** Montserrat 58 px branca com sombra suave, 3 palavras por bloco, sem palavra amarela nem caixas, escondida durante o gancho e desviando automaticamente da seta laranja (`y=960`).
  - **Velocidade & Vídeo de Calça/Saia:** vídeos falados (`clean_voice`) rodam automaticamente a **1,2x** (pedido fixo da Fran); peças de baixo (`calça`, `saia`, `short`, `wide leg`, `pantalona`, `ballon`) sobem textos para a altura da blusa (`y=880`, legenda `y=1080`) e **desligam o zoom automaticamente** para mostrar a peça inteira!
  - **Grafias da Fran:** usar `Petit` (nunca "petite") e `Ballon` (para calça barrel). **Nunca incluir críticas negativas ao produto.**
- **REGRA DE OURO DE ÁUDIO (NUNCA DEIXAR A FRAN FALANDO MUDA!):**
  - **NUNCA** coloque `audio_mode: "mute_for_trending"` em um trecho onde a Fran está falando para a câmera (boca mexendo sem voz fica estranho e derruba retenção!).
  - Variações `mute_for_trending` (mudo + música oficial do TikTok Shop) **SÓ podem usar arquivos visuais sem fala** (`has_speech == false`) ou trechos puramente silenciosos de movimento/detalhe (0 palavras em `words_json`).
  - Se uma peça **só tem vídeos dela falando**, **TODAS as variações (V1, V2, V3) devem ser `clean_voice` + `subtitles_enabled: true`** (mantendo a voz dela + legenda Montserrat + `1,2x`), diferenciando cada variação por **gancho diferente + recorte/ordem diferente da fala** (ex.: V1 provador completo 22–35s; V2 corte direto ao ponto 12–18s; V3 foco em detalhe/tecido/caimento 14–20s).
- **Mínimo 3 variações genuinamente distintas por peça** (quando houver material suficiente) para abastecer a cadência de **4 a 6 vídeos/dia**:
  - **V1:** Melhor versão principal (`talking_head` com `clean_voice` se houver fala, ou `visual_tryon` completo com `mute_for_trending` se for silencioso).
  - **V2:** Se houver takes visuais sem fala, `visual_tryon` curto (8–12s, `mute_for_trending`); se a peça só tiver vídeo falado, `problem_solution` ou `talking_head` curto (12–18s, `clean_voice`, começando direto no ponto mais forte da fala + gancho diferente).
  - **V3:** Ângulo alternativo (`detail_closeup` se houver take visual sem fala, ou `talking_head` focado em tecido/acabamento/caimento com `clean_voice` se for falado).
- **Hook em 0.0s (sem pose parada) & Final com Frase Completa:** sempre cortar lixo inicial (ajuste de celular, silêncio, entrada no quadro, "oi gente", pose parada para capa) — **E SEMPRE terminar segmentos falados no final de uma frase completa** (conferindo `transcript_text`), nunca no meio de uma frase ou palavra! O motor FFmpeg também protege automaticamente contra cortes no meio da voz e adiciona fade suave no encerramento.
- **Proteção da Voz da Fran:** vídeos `clean_voice` (falados) NUNCA recebem música da biblioteca CreatOK por cima da fala; apenas vídeos `mute_for_trending` (visuais sem fala) recebem `selected_music` automática.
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
