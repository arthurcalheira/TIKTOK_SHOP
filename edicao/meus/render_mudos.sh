until grep -q ALLDONE /tmp/claude-0/-home-user/08ff2e97-1c00-521c-b15a-0d74ee7add1d/tasks/be0qr82st.output 2>/dev/null; do sleep 10; done
E=/home/user/analise-conteudos/scripts/edicao; M=/tmp/claude-0/-home-user/08ff2e97-1c00-521c-b15a-0d74ee7add1d/scratchpad/meus; O=$M/../entregas
set -a; source $E/padrao.env; set +a; export FONTDIR=$E/fontes ZOOM_DEST=0.12 ZOOM_RAMPA=1.0 ZOOM_JUNTA=0
for p in "IMG_5388:meus_5388_macacao_SEM_FALA" "IMG_8460:meus_8460_vestido_curto_SEM_FALA" "IMG_8515:meus_8515_vestido_longo_SEM_FALA"; do n=${p%%:*}; o=${p#*:}
  cd $M/v_$n; T=$(ffprobe -v error -show_entries format=duration -of csv=p=0 cut.mov)
  python3 $E/renderizar_reel.py cut.mov cut_words.json ../../calca/yunet.onnx master.mp4 2>&1 | grep frames
  CONGELA_FIM=0.04 python3 $E/emendar_trechos.py master.mp4 $O/${o}_MAXIMA.mp4 "[[0,$T,0]]" celular | tail -1
done; echo MUDOSDONE
