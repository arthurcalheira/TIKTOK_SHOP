S=/tmp/claude-0/s/099323467776/scratchpad; E=$S/pipe/scripts/edicao; cd $S/farm; mkdir -p $S/entregas
set -a; . $E/padrao.env; set +a; export FONTDIR=$E/fontes
r(){ n=$1; nome=$2; fim=$3; shift 3; cd $S/farm/$n; O=$S/entregas/farm_${nome}_tiktok_MAXIMA.mp4
 env "$@" python3 $E/renderizar_reel.py cut.mov cut_words.json yunet.onnx master.mp4 > render.log 2>&1 || { echo "$nome RENDER FALHOU"; tail -3 render.log; return; }
 env "$@" python3 $E/emendar_trechos.py master.mp4 $O "[[0,$fim,0]]" celular > enc.log 2>&1; tail -1 enc.log; ls -l $O
 ffmpeg -v error -threads 1 -i $O -f null - && echo "$nome DECODE_OK"
 ffmpeg -v error -y -threads 1 -i $O -vf "fps=${FPSS:-1.5},scale=-2:440,tile=12x4" -frames:v 1 sheet_m.jpg; ffmpeg -v error -y -sseof -5 -i $O -ar 16000 -ac 1 fim.wav; }
r 1989 vestido_tomara_que_caia 23.4 CAP_FROM=2.4 SOMBRA=2.0 CAP_Y2=960 "CAP_RANGES=[[11.6,99]]" &
( FPSS=3; r 1988 vestido_tomara_que_caia_sem_fala 5.63 ZOOM_DEST=0.12 ZOOM_RAMPA=0.4 ZOOM_JUNTA=0 CONGELA_FIM=0.04 SOMBRA=2.0 ) & wait; echo FIM
