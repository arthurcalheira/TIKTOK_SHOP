# S = scratchpad com pipe/ (scripts/edicao do analise-conteudos, branch claude/fashion-content-performance-analysis-z2lvqh, com o renderizar_reel.py desta pasta), hf/ e v/
S=/tmp/claude-0/s/099323467776/scratchpad; E=$S/pipe/scripts/edicao; cd $S/v; mkdir -p $S/entregas; O=$S/entregas/renner_calca_oncinha_tiktok_MAXIMA.mp4
set -a; . $E/padrao.env; set +a; export FONTDIR=$E/fontes
CAP_FROM=3.05 CAP_Y=640 CAP_Y2=900 CAP_RANGES='[[0,5.81],[20.31,99]]' SEM_ZOOM='[[0,99]]' SOMBRA=2.0 python3 $E/renderizar_reel.py cut.mov cut_words.json yunet.onnx master.mp4 > render.log 2>&1 || { tail -5 render.log; exit 1; }
python3 $E/emendar_trechos.py master.mp4 $O "[[0,24.96,0]]" celular | tail -1; ls -l $O
ffprobe -v error -select_streams v -show_entries stream=codec_name,profile,level,r_frame_rate,width,height -of csv=p=0 $O
ffmpeg -v error -i $O -f null - && echo DECODE_OK
ffmpeg -v error -y -i $O -vf "fps=1.5,scale=-2:480,tile=11x4" -frames:v 1 sheet_m.jpg
ffmpeg -v error -y -sseof -6 -i $O -ar 16000 -ac 1 fim.wav
HF_HOME=$S/hf HF_HUB_OFFLINE=1 python3 -c "
from faster_whisper import WhisperModel
import wave,numpy as np
w=wave.open('fim.wav'); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
print(' '.join(s.text for s in WhisperModel('large-v3',device='cpu',compute_type='int8',cpu_threads=4).transcribe(a,language='pt')[0]))"
