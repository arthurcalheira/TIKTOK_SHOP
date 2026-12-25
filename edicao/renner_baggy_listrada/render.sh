P=/tmp/claude-0/-home-user/08ff2e97-1c00-521c-b15a-0d74ee7add1d/scratchpad; E=/home/user/analise-conteudos/scripts/edicao; cd $P/listr/w; O=$P/entregas/renner_calca_baggy_listrada_tiktok_MAXIMA.mp4
set -a; . $E/padrao.env; set +a; export FONTDIR=$E/fontes
CAP_FROM=3.2 CAP_Y=975 CAP_Y2=975 SEM_ZOOM='[[0,99]]' SOMBRA=1.6 python3 $E/renderizar_reel.py cut.mov cut_words.json yunet.onnx master.mp4 > render.log 2>&1 || { tail -5 render.log; exit 1; }
python3 $E/emendar_trechos.py master.mp4 $O "[[0,27.92,0]]" celular | tail -1; ls -l $O
ffmpeg -v error -i $O -f null - && echo DECODE_OK
ffmpeg -v error -y -i $O -vf "fps=1.5,scale=-2:480,tile=11x4" -frames:v 1 sheet_m.jpg
ffmpeg -v error -y -i $O -ar 16000 -ac 1 fim.wav
HF_HOME=/tmp/claude-0/-home-user-TIKTOK-SHOP/08ff2e97-1c00-521c-b15a-0d74ee7add1d/scratchpad/hf HF_HUB_OFFLINE=1 python3 -c "
from faster_whisper import WhisperModel
import wave,numpy as np
w=wave.open('fim.wav'); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
print(' '.join(s.text for s in WhisperModel('large-v3',device='cpu',compute_type='int8',cpu_threads=4).transcribe(a,language='pt')[0]))"
