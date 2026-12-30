# Edição TikTok Shop

Usa o pipeline do repositório `analise-conteudos` (`scripts/edicao/`, padrão em `GUIA_EDICAO.md`). Aqui ficam só as diferenças do TikTok.

## Seta para o carrinho laranja (28/11)
- `seta_carrinho.py`: seta laranja que balança e aponta para o link do produto, no canto inferior esquerdo (ponta em y≈1478 de 1920, x≈175). Vem com o texto "clica aqui no / CARRINHO LARANJA 🛒" no estilo D.
- No config: `["SETA|linha em itálico|LINHA EM CAIXA ALTA", ini, fim]`. Copiar `seta_carrinho.py` para `scripts/edicao/` e usar o `renderizar_reel.py` desta pasta, que trata o item `SETA|`.
- Enquanto a seta aparece, a legenda sobe para `CAP_Y2=960` (`CAP_RANGES` com os trechos da seta) para não colar no texto da seta.
- No TikTok não tem "Comenta QUERO": o CTA é a seta, junto com a fala "clica aqui no carrinho laranja".
- Área coberta pelo TikTok: link do produto, @ e legenda a partir de y≈1490; botões na coluna x>950. `mock_tiktok.py` simula essa área num quadro para conferir.

## Vídeos
- `cea_vestido_listrado/`: vestido listrado C&A (blocos, palavras e config). Seta em 3 momentos: "campeão de vendas", "o desconto vai pro carrinho" e o CTA final.
- `renner_jeans_premium/` e `renner_calca_reta_vestida/` (29/11): calça reta premium Renner (Drive "Calça reta premium"). Vídeo de calça: na parte vestida, textos na blusa (destaques y=880, legenda 1080) e `SEM_ZOOM`. Na parte com as calças na mão, legenda em 1180 e destaques em 1330. Variáveis de render em `render_ambos.sh`.
- Gancho no estilo mais natural para o TikTok: 1ª linha em caixa alta (Montserrat) + pergunta em itálico, sem a marca gigante.
- `renner_calca_reta/`: calça reta premium Renner (29/11), trecho do vídeo "conjuntos pra não errar". Vídeo de calça: textos na blusa (880), legenda 1080, sem zoom. Seta em 2 momentos ("veste bem demais" e o fim); como ela não fala o CTA, a seta final fica no congelamento de 2 s.
- O `renderizar_reel.py` do `analise-conteudos` já trata `SETA|` (29/11) e tem `seta_carrinho.py`: não precisa mais copiar daqui.
- `vestido_concha/` (29/11): vestido estampa de concha no provador, direto na máxima. Peça clara (`SOMBRA=1.6`); seta na alça e no fim.
- `seta_por_cima.py` (30/11): põe a seta num vídeo **já editado** (ex.: baixado do Instagram), sem refazer cor e legenda, e tira a marca d'água com `delogo`. Sandálias: corte antes do "Comenta QUERO", marca d'água do Instagram tirada (canto superior direito até 9,1 s e lado esquerdo de 9,1 a 18 s, no arquivo 720p), `SETA_PONTA_Y=1440` para não cobrir a legenda já gravada.
- `renner_wide_leg/` (03/12): wide leg Renner, vestida em casa. Vídeo de calça (textos na blusa, sem zoom); 3 setas (veste bem, preço, CTA falado).
- `renner_vestido_renda/` (06/12): vestido de renda sem alça Renner. Take sem fala (costas e fenda) entra como B-roll sobre "com fenda"; saiu "super casa".
- `bras_vestido_fada/` (06/12): vestido de fada branco bordado (coleção Silvia Braz × Riachuelo), direto na máxima; gancho "SILVIA BRAZ × RIACHUELO".
- `bras3_vestido_estampa/` (06/12): vestido de viscose creponada estampado (Braz 3 = coleção Silvia Braz × Riachuelo), direto na máxima; gancho "SILVIA BRAZ × RIACHUELO".
- `riachuelo_vestido_preto/` (06/12): vestido mais vendido da Riachuelo, cor preta. Sem o final que anuncia o vermelho (não aparece no arquivo).
- `meus/` (06/12, pasta "Meus"): 5 vídeos com fala no formato TikTok Shop (configs `exemplo_config_meus_*`) e 3 sem fala (`render_mudos.sh`): só 1,2x + zoom (ZOOM_DEST=0.12 em janelas escolhidas, texto vazio " "), sem som para ela pôr música, sem congelar o fim.
- Troca com várias palavras na legenda: os configs `meus_*` quebram a troca em palavras separadas antes de salvar (senão vira uma linha longa com letra miúda).
- `vestido_listrado_azul/` (07/12): introdução jogando a sacola (outro vídeo, NOCUT no trecho sem fala) + só o vestido listrado azul (2ª tentativa da fala).
- **Seta discreta (13/12, pedido dela):** `["SETAD|confere seu tamanho aqui", ini, fim]` — uma linha em itálico, menor, e seta a 70%. `sarja_wide_leg/`: só a parte da calça wide leg de sarja (saem blusa, macacão e o "pede aqui embaixo").
- `renner_wide_leg_branca/` (08/12): wide leg BRANCA Renner (outra calça, não a de 03/12), versão TikTok do Reels de 07/12 (analise-conteudos `projetos/renner_wide_leg`): o CTA do Reels sai e entra o take dela do "carrinho laranja" (IMG_3420). Vídeo de calça: SEM_ZOOM, destaques na regata (860), legenda 1000 (960 na seta). Seta no "Mas olha como veste" e no CTA falado até o fim (congelamento de 2 s).
- `renner_vestido_mais_vendido/` (15/12): vestido vinho mais vendido da Renner, gancho "menor preço na loja oficial do TikTok Shop", setas discretas. `renderizar_reel.py`: tamanhos M, G, GG, PP ficam em maiúscula na legenda.
- `cea_vestido_tule_azul/` (13/12): vestidos longos de tule C&A, TERRACOTA + AZUL, trecho do Reels "vestidos longos custo-benefício" (analise-conteudos `projetos/cea_vestidos_tule_custo_beneficio`). 1ª versão era só o azul; ela pediu o terracota junto ("expliquei mais no terracota, no azul só mostrei"). Gancho em texto, destaques 1240, seta discreta (SETAD "confere seu tamanho aqui") no "tamanho P" e no fim, com congelamento de 2 s. SETAD agora também no renderizar_reel.py do analise-conteudos.
- `renner_conjuntos_sem_fala/` (14/12): conjuntos Renner SEM FALA com cortes dinâmicos (21 cenas curtas, áudio mudo para música em alta), gancho com RENNER, nome de cada conjunto e SETAD no fim. Montado direto por `build.py` + `cut_words.json` sem palavras.
- `renner_vestidos_sem_fala/` (15/12): 3 vestidos Renner SEM FALA. Ela quer TikTok SEPARADO, um vídeo por arquivo/produto (4 vídeos, `spec.json` + `gen.sh`), não tudo junto.
- `renner_oncinha_provador/` (15/12): oncinha COM FALA (provador normal) no formato TikTok, junto com os 4 sem fala. Seta discreta só no fim (com destaque na tela, a seta encosta nele).
- `renner_vinho_provador/` e `renner_preto_provador/` (15/12): vinho e preto chiffon COM FALA no formato TikTok. Regra dela: todo vídeo que ela mandou falando ganha também a versão TikTok com fala (além do sem fala).
- `renner_short_saia/` (16/12): short saia Renner no cabide (textos no teto: y=300, legenda 420), seta discreta; saiu o "né? No TikTok Shop" repetido.
- `renner_sabrina_sato/` (16/12): curtinho bordado em pedrarias, collab Sabrina Sato × Renner; seta discreta.
- `blusa_franjas/` (17/12): blusa bordada da Renner em paetê com franjas de miçanga + pantalona; seta discreta.
- `renner_oncinha_relampago/` (17/12): vídeo sem fala acelerado 1,3x com zooms rápidos, frase "ACHEI EM OFERTA RELÂMPAGO / esse vestido na loja oficial da Renner" e seta discreta; sem som. Estampa forte: SOMBRA=2.0.
- `renner_mais_vendido_vermelho/` (17/12): mesmo vestido mais vendido, agora no vermelho (no cabide); foto dela com o bordô recortada como adesivo à direita, abaixo do rosto (top ≈ y 800), enquanto ela fala da foto. Adesivo de 960 px cobria o rosto; 780 px ficou bom.
- `cea_blusa_peplum/` (17/12): blusa peplum sem alça de laise C&A + wide leg C&A; seta discreta.
- `renner_mais_vendido_vermelho_vestida/` (18/12): o mais vendido da Renner no vermelho, vestida no provador; seta discreta.
- `renner_blusa_poa/` (18/12): blusa poá amarelo manteiga Renner + calça cargo acetinada; seta discreta.
- `blusa_vinho/` (18/12): blusa vinho da Renner, sem fala (versão final de 10 s), 1,3x + zooms, gancho curto e seta discreta no fim; sem som.
- `vestido_alca_paete/` (18/12): vestido de alça com paetê da Renner (branco); gancho "na loja oficial da Renner no TikTok Shop" e seta final "tá na loja oficial da Renner aqui".
- `riachuelo_calca_barrel_rosa/` (20/12): calça barrel rosinha paisley Riachuelo; vídeo de calça (textos 880, legenda 1080, sem zoom), seta discreta.
- `cea_vestido_floral_liberty/` (20/12): vestido floral liberty da C&A (viscose, babado no busto, lastex atrás); gancho "na loja oficial da C&A no TikTok Shop", seta discreta no tamanho e seta final "tá na loja oficial da C&A aqui".
- `renner_short_saia_liberty/` (20/12): short saia de sarja estampa liberty da Renner (peça de baixo: destaques em 640 e legenda em 520, na blusa; sem zoom); gancho "na loja oficial da Renner no TikTok Shop", seta no tamanho (38/36) e seta final "tá na loja oficial da Renner aqui". Whisper ouviu "Outros dias" onde ela diz "o 36".
- `renner_mais_vendido_vermelho_sem_fala/` (20/12): mais vendido da Renner no vermelho, SEM FALA (música no TikTok): 1,3x, 4 zooms, gancho "VESTIDO MAIS VENDIDO DA RENNER / na loja oficial da Renner no TikTok Shop", seta final "tá na loja oficial da Renner aqui"; sem som.
- `riachuelo_barrel_rosa_esgotou/` (20/12): 2ª gravação da calça barrel rosa Riachuelo (abertura com sacola + prova), sem "comenta" e sem cupom; gancho "A CALÇA BARREL QUE ESGOTOU / agora estampada, na Riachuelo"; destaques 860, legenda 980 (1740 com a calça na mão), sem zoom; seta no 34 e no fim.
- `vestido_listrado_longo_praia/` (21/12): vestido longo listrado sem forro, praia/resort, da Riachuelo (nome no gancho e na seta final); estampa forte SOMBRA=2.0; seta no P e no fim.
- `riachuelo_paula_furtado/` (22/12): collab Riachuelo × Paula Furtado, 3 vídeos separados (conjunto listrado, curtinho de viscose, floral); um config só com o nome da peça como argumento; destaques 1210, legenda 1350 (1110 com a seta); setas "confere seu tamanho aqui" e "a collab tá aqui no carrinho".
- `riachuelo_saia_listra/` (23/12): saia listrada de tricoline + top dupla face; loja e collab (Riachuelo × Paula Furtado) deduzidas da fala "blusa da collab" e da estampa, a confirmar com ela; setas no 36, no P/36 e no fim.
- `riachuelo_barrel_danone/` (23/12): barrel rosa Riachuelo tirada de um vlog do dia (só a parte da calça); enquadramento baixo: destaques 480, legenda 600. O "da Nune/Noni/anônimo" do Whisper é **danone** (rosinha danone).
- `renner_jeans_franjas/` (25/12): Renner, vestido jeans recorte basque e vestido crochetado com franjas; cada um com vídeo falado e vídeo sem fala em takes dinâmicos (~10 s); ganchos com a loja oficial da Renner.
- `renner_baggy_listrada/` (25/12): Renner, calça baggy listrada rosa goiaba; introdução da sacola sem a calça branca + provador só da listrada; textos na blusa, seta no meio e no fim.
- `renner_calca_oncinha/` (25/12): Renner, calça de oncinha balloon cropped, provador falado; textos na blusa em 3 alturas (CAP_RANGES), seta em "1,64 m" e no fim. As notas dizem como remontar o ambiente.
- `farm_vestidos/` (26/12): Farm, 3 vestidos (azul do Rio, tule marrom de coqueiros e tomara que caia), 6 vídeos separados: 3 falados e 3 sem fala. Seta "o vestido tá aqui no carrinho".
- `renner_saida_praia/` (26/12): Renner, saída de praia roxa transpassada, introdução + peça, sem o biquíni; textos grandes acima da cabeça (ela pediu), roupa livre.
- `havaianas_farm/` (26/12): Havaianas + Farm Rio, unboxing sem fala, takes a 1,3x com close na estampa e contraste reforçado.
- `renner_blusa_poa_so_blusa/` (26/12): mesma gravação da blusa poá, agora só a blusa (a calça não tem no TikTok Shop); gancho acima da cabeça, destaques sobre a calça preta.
- `riachuelo_paula_top_saia/` (26/12): collab Riachuelo + Paula Furtado, saia listrada e top em dois vídeos separados; imagem desce no quadro para os textos ficarem acima da cabeça.
- `renner_vermelho_floral_renda/` (27/12): pasta "Renner mais vendido", vestido vermelho, vestido acetinado floral e conjunto de renda em três vídeos separados; textos grandes acima da cabeça, só legenda quando ela chega perto.
- `renner_premium_wide_barrel/` (27/12): pasta "Calça Renner premium", três vídeos separados: wide leg (IMG_0897, 34 s), barrel (IMG_0901, 35 s) e reta (IMG_0894, 41 s; refaz a `renner_calca_reta_vestida/` de 29/11 no formato novo). `desce.py` desce a imagem só onde há parede livre acima da cabeça (rampa suave), para os textos grandes ficarem acima dela; nos trechos bem de perto, só legenda.
- `cea_barrel_sacola/` (27/12): pasta "Cea comprinhas", introdução com a sacola (IMG_5319) + só a calça barrel (IMG_5342), 16 s. Usa `renner_premium_wide_barrel/desce.py` com `rampa.json`. `PELE_DB=0 PELE_DA=0` (variáveis novas em `renderizar_reel.py`, linha do `corrigir_pele`; padrão -8 e 2.5) desliga a correção de pele, que rosava a sacola de papel.
- `novos_loja_oficial/` (30/12): 7 vídeos separados (6 com fala + canelado sem fala). `pecas.py` tem cortes, legendas e destaques de cada peça em TEMPO DO BRUTO; `montar.py` corta, legenda, mede a cabeça e desce a imagem sozinho para os destaques ficarem ACIMA DA CABEÇA (tira o destaque quando ela encosta no topo). `faz.sh tudo NOME DIR LOG SAIDA` faz do corte ao MÁXIMA. "Parece Farm, mas é Renner" nos estampados; jaqueta e blusa jeans sem falar da calça; laise é C&A.
- `cea_blusa_poa/` (30/12): pasta "Poá", blusa tomara que caia de poá, loja oficial C&A, dois vídeos separados (IMG_6228, 29 s, e IMG_6229, 27 s). Usa `novos_loja_oficial/montar.py` com `PECAS` apontando para esta pasta. Seta "confere seu tamanho aqui" quando ela mesma manda conferir no carrinho laranja; barrel fica só como citação ("tá na vitrine"). `PELE_DB=0 PELE_DA=0`: com ombro de fora a correção de pele deixava os braços rosados; comparar a pele com o bruto antes de entregar.
