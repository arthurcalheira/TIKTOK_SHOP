# uso: bash render.sh DIR NOME CAP_FROM FIM CAP_Y SOMBRA
S=/tmp/claude-0/s/099323467776/scratchpad; E=/tmp/claude-0/s/099323467776/scratchpad/pipe/scripts/edicao; cd $S/sacola/$1
set -a; . $E/padrao.env; set +a; export FONTDIR=$E/fontes CAP_FROM=$3 SOMBRA=$6 CAP_Y=$5 TOPO_SEGURO=210
O=$S/entregas/cea_$2_tiktok_MAXIMA.mp4
export PELE_DB=0 PELE_DA=0   # a pele já vem boa; a correção rosava a sacola de papel
python3 $E/renderizar_reel.py cut.mov cut_words.json yunet.onnx master.mp4 > render.log 2>&1 || { echo FALHOU; tail -3 render.log; echo FIM; exit 1; }
python3 $E/emendar_trechos.py master.mp4 $O "[[0,$4,0]]" celular 2>&1 | tail -1
ffmpeg -v error -i $O -f null - && echo DECODE_OK &
ffmpeg -v error -y -i $O -vf "fps=1.5,scale=-2:440,tile=12x6" -frames:v 1 sheet_m.jpg &
ffmpeg -v error -y -sseof -14 -i $O -ar 16000 -ac 1 fim.wav; wait
HF_HOME=$S/hf HF_HUB_OFFLINE=1 python3 -c "
from faster_whisper import WhisperModel
import wave,numpy as np
m=WhisperModel('large-v3',device='cpu',compute_type='int8',cpu_threads=4)
w=wave.open('fim.wav'); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
print(' '.join(s.text for s in m.transcribe(x,language='pt')[0]))"
echo FIM
