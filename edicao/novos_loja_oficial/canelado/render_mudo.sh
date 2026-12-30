cd /tmp/claude-0/s/099323467776/scratchpad/novos/8839; python3 /home/user/TIKTOK_SHOP/edicao/renner_premium_wide_barrel/desce.py rampa.json cut0.mov cut.mov
E=/tmp/claude-0/s/099323467776/scratchpad/pipe/scripts/edicao; set -a; . $E/padrao.env; set +a; export FONTDIR=$E/fontes ZOOM_DEST=0.12 ZOOM_RAMPA=0.4 ZOOM_JUNTA=0 CONGELA_FIM=0.04 SOMBRA=2.0 TOPO_SEGURO=210
O=/tmp/claude-0/s/099323467776/scratchpad/entregas/renner_vestido_canelado_sem_fala_tiktok_MAXIMA.mp4
python3 $E/renderizar_reel.py cut.mov cut_words.json yunet.onnx master.mp4 > render.log 2>&1 || { echo FALHOU; tail -n 3 render.log; echo FIM; exit 1; }
python3 $E/emendar_trechos.py master.mp4 $O "[[0,10.73,0]]" celular 2>&1 | tail -n 1
ffmpeg -v error -i $O -f null - && echo DECODE_OK
ffmpeg -v error -y -i $O -vf "fps=2,scale=-2:440,tile=12x2" -frames:v 1 sheet_m.jpg
ffmpeg -hide_banner -i $O -af volumedetect -vn -f null - 2>&1 | grep max_volume; echo FIM
