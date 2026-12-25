P=/tmp/claude-0/-home-user/08ff2e97-1c00-521c-b15a-0d74ee7add1d/scratchpad/ren4; E=/home/user/analise-conteudos/scripts/edicao
set -a; . $E/padrao.env; set +a; export FONTDIR=$E/fontes
r(){ n=$1; nome=$2; fim=$3; shift 3; cd $P/$n; O=$P/../entregas/renner_${nome}_tiktok_MAXIMA.mp4
 env "$@" python3 $E/renderizar_reel.py cut.mov cut_words.json yunet.onnx master.mp4 > render.log 2>&1 || { echo "$nome RENDER FALHOU"; tail -3 render.log; return; }
 env "$@" python3 $E/emendar_trechos.py master.mp4 $O "[[0,$fim,0]]" celular > enc.log 2>&1; tail -1 enc.log; ls -l $O
 ffmpeg -v error -threads 1 -i $O -f null - && echo "$nome DECODE_OK"
 ffmpeg -v error -y -threads 1 -i $O -vf "fps=${FPSS:-1},scale=-2:480,tile=11x4" -frames:v 1 sheet_m.jpg; ffmpeg -v error -y -sseof -5 -i $O -ar 16000 -ac 1 fim.wav; }
r 1 vestido_jeans 38.64 CAP_FROM=3.1 SOMBRA=1.4 CAP_Y2=960 "CAP_RANGES=[[12.36,15.19],[23.9,28.65],[35.67,99]]" &
( r 3 vestido_franjas 18.24 CAP_FROM=3.35 SOMBRA=1.6 CAP_Y2=960 "CAP_RANGES=[[12.43,99]]"
  M="ZOOM_DEST=0.12 ZOOM_RAMPA=0.4 ZOOM_JUNTA=0 CONGELA_FIM=0.04"; FPSS=2
  r 2 vestido_jeans_sem_fala 9.23 $M SOMBRA=1.4; r 4 vestido_franjas_sem_fala 9.83 $M SOMBRA=1.6 ) & wait; echo FIM
