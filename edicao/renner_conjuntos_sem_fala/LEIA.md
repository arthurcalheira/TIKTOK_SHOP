# Renner conjuntos para o verão — TikTok Shop SEM FALA (14/12)
Mesmos brutos do Reels (analise-conteudos `projetos/renner_conjuntos_verao`, Drive 1ux8tP_RsN7NRRSOjP4NfNQ35PDoA_PUB).
Pedido dela: "vídeo sem fala, cortes dinâmicos para colocar música em alta, escreve Renner no gancho".
- `shots.json`: 21 cenas de 1,3–2,6 s (loja com as peças na mão + 5 por conjunto: renda, viscolinho, cordonê preto, cordonê bege), velocidade normal.
- `build.py T RAW`: corta e emenda as cenas com áudio mudo (anullsrc) → cut.mov 35,7 s.
- `cut_words.json`: sem palavras (sem legenda); gancho hook.png (`"conjuntos|para o verão" "RENNER" ""`, sem %) em HOOK_Y=1190; nome de cada conjunto (1240) por 2,2 s no início dele; SETAD "confere seu tamanho aqui" do close do cordonê até o fim.
- Render: padrao.env + SUAVE=3 BRILHO_ROSTO=0.4 CAP_FROM=99; entrega `CONGELA_FIM=1.5 emendar_trechos.py master saida '[[0,35.7,0]]' celular` com o FILTRO de cor de sempre. 37,2 s, 37 MB, sem som.
