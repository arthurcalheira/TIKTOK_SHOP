# Renner 3 vestidos — TikTok Shop SEM FALA (15/12)
Drive 1xts7XByASQs7AvYOdI5IV4J2tG__wA23 (4 vídeos: IMG_4614 e IMG_4615 oncinha, IMG_8053 vinho midi drapeado, IMG_0680 chiffon estampado preto).
Mesmo formato de `renner_conjuntos_sem_fala/` (build.py de lá): abre com prévia rápida dos 3 (0,9 s cada) sob o gancho
`"vestidos|que vestem bem" "RENNER" ""` (HOOK_Y=1190), depois 6 cenas por vestido com 2 destaques cada (falas dela: tecido encorpado/amarração na frente;
"mais vendido", "toque geladinho", franzido que disfarça a barriga; chiffon, decote degagê, "digno de eventos"). SETAD no fim, CONGELA_FIM=1.5. 33,2 s, 33 MB, sem som.
**Ela quis SEPARADO (15/12): "é para mandar tudo separado no formato TikTok"** → 4 vídeos, um por arquivo (`spec.json` + `gen.sh`):
oncinha_curto (IMG_4614, 9 s), oncinha_detalhes (IMG_4615, 14 s), vinho_mais_vendido (IMG_8053, 16 s), preto_chiffon (IMG_0680, 17 s).
Cada um: gancho "<itálico>" + RENNER (1190), até 3 destaques, SETAD no fim, CONGELA_FIM=1.5, sem som. Regra: vários produtos → um vídeo por produto/arquivo.
Cuidado: não rodar dois gen.sh ao mesmo tempo (corrompeu os arquivos na 1ª tentativa).
