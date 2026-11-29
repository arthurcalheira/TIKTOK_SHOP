E=/home/user/analise-conteudos/scripts/edicao; D=/tmp/claude-0/-home-user/08ff2e97-1c00-521c-b15a-0d74ee7add1d/scratchpad/calca
set -a; source $E/padrao.env; set +a; export FONTDIR=$E/fontes
cd $D/vA && CAP_FROM=7.18 CAP_Y=1180 CAP_SWITCH=26.04 CAP_Y2=1080 SEM_ZOOM='[[26.04,99]]' python3 $E/renderizar_reel.py cut.mov cut_words.json ../yunet.onnx master.mp4 2>&1 | grep frames &
cd $D/vB && CAP_FROM=3.48 CAP_Y=1080 SEM_ZOOM='[[0,99]]' python3 $E/renderizar_reel.py cut.mov cut_words.json ../yunet.onnx master.mp4 2>&1 | grep frames &
wait; echo done
