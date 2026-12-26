# uso: bash render.sh saia|top CAP_FROM FIM CAP_Y
S=/tmp/claude-0/s/099323467776/scratchpad; E=/tmp/claude-0/s/099323467776/scratchpad/pipe/scripts/edicao; cd $S/riach/$1
if [ $1 = top ]; then F=40 D=250; else F=60 D=200; fi   # faixa do topo esticada / quanto desce
[ -f cut0.mov ] || cp cut.mov cut0.mov
ffmpeg -v error -y -i cut0.mov -filter_complex "[0:v]split[a][b];[b]crop=1080:$F:0:0,scale=1080:$((F+D))[c];[a]crop=1080:$((1920-F)):0:$F[d];[c][d]vstack,crop=1080:1920:0:0,setsar=1[v]" -map "[v]" -map 0:a -c:v libx264 -crf 12 -preset veryfast -pix_fmt yuv420p -c:a copy cut.mov
set -a; . $E/padrao.env; set +a; export FONTDIR=$E/fontes CAP_FROM=$2 SOMBRA=2.0 CAP_Y=$4 TOPO_SEGURO=230
O=$S/entregas/riachuelo_paula_$1_tiktok_MAXIMA.mp4
python3 $E/renderizar_reel.py cut.mov cut_words.json yunet.onnx master.mp4 > render.log 2>&1 || { echo FALHOU; tail -3 render.log; echo FIM; exit 1; }
python3 $E/emendar_trechos.py master.mp4 $O "[[0,$3,0]]" celular 2>&1 | tail -1
ffmpeg -v error -i $O -f null - && echo DECODE_OK &
ffmpeg -v error -y -i $O -vf "fps=2,scale=-2:620,tile=10x2" -frames:v 1 sheet_m.jpg &
ffmpeg -v error -y -i $O -ar 16000 -ac 1 fim.wav; wait
HF_HOME=$S/hf HF_HUB_OFFLINE=1 python3 -c "
from faster_whisper import WhisperModel
import wave,numpy as np
m=WhisperModel('large-v3',device='cpu',compute_type='int8',cpu_threads=4)
w=wave.open('fim.wav'); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
print(' '.join(s.text for s in m.transcribe(x,language='pt')[0]))"
echo FIM
