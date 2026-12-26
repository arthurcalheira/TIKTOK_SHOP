S=/tmp/claude-0/s/099323467776/scratchpad; E=$S/pipe/scripts/edicao; cd $S/havaianas/5767
set -a; . $E/padrao.env; set +a; export FONTDIR=$E/fontes ZOOM_DEST=0.12 ZOOM_RAMPA=0.4 ZOOM_JUNTA=0 CONGELA_FIM=0.04 SOMBRA=2.0 NITIDEZ=0.25
O=$S/entregas/havaianas_farm_rio_sem_fala_tiktok_MAXIMA.mp4
python3 $E/renderizar_reel.py cut.mov cut_words.json yunet.onnx master.mp4 > render.log 2>&1 || { echo FALHOU; tail -3 render.log; exit 1; }
python3 $E/emendar_trechos.py master.mp4 $O "[[0,10.77,0]]" celular 2>&1 | tail -1; ls -l $O
ffmpeg -v error -i $O -f null - && echo DECODE_OK
ffmpeg -v error -y -i $O -vf "fps=2.5,scale=-2:440,tile=11x3" -frames:v 1 sheet_m.jpg
ffmpeg -hide_banner -i $O -af volumedetect -vn -f null - 2>&1 | grep max_volume; echo FIM
