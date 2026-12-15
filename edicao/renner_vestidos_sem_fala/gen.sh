set -e
E=/home/user/analise-conteudos/scripts/edicao; S=/tmp/claude-0/-home-user-analise-conteudos/49cab87a-2316-5bb7-b2b8-9b0c8de419fd/scratchpad; B=/tmp/claude-0/-home-user-analise-conteudos/49cab87a-2316-5bb7-b2b8-9b0c8de419fd/scratchpad/v65/sep
for n in oncinha_curto oncinha_detalhes vinho_mais_vendido preto_chiffon; do
  T=$B/$n; mkdir -p $T/seg; cd $T
  python3 -c "import json;json.dump(json.load(open('$B/spec.json'))['$n']['shots'],open('shots.json','w'))"
  python3 /home/user/tiktok_shop/edicao/renner_conjuntos_sem_fala/build.py $T $S/v65/raw
  H=$(python3 -c "import json;print(json.load(open('$B/spec.json'))['$n']['hook'])")
  (cd $E; FONTDIR=fontes CURSIVA_TAM=135 python3 gancho_script.py $T/hook.png "$H" "RENNER" "")
  python3 - $n <<'PY'
import json,sys
sp=json.load(open("/tmp/claude-0/-home-user-analise-conteudos/49cab87a-2316-5bb7-b2b8-9b0c8de419fd/scratchpad/v65/sep/spec.json"))[sys.argv[1]]; st=json.load(open("starts.json")); s=st["starts"]+[st["tot"]]; TOT=st["tot"]
h=s[sp["hook_ate"]]
dest=[["HOOK",0,h-0.05,1190]]
for i,txt in sp["labels"]: dest.append([txt,s[i]+0.1,min(s[i]+2.2,s[i+1]+0.9),1240,64])
dest.append(["SETAD|confere seu tamanho aqui",s[sp["seta_de"]]+0.2,"END"])
json.dump({"words":[],"bounds":[0,TOT],"blocks":[0],"cuts":[0],"keep":[],"dest":dest,"labels":[],"rep":[],"repall":{},"frases":[]},open("cut_words.json","w"),ensure_ascii=False)
print(sys.argv[1],TOT,dest)
PY
  (set -a; . $E/padrao.env; set +a; export FONTDIR=$E/fontes LABEL_Y=270 HOOK_PNG=$T/hook.png CRF_MASTER=16 SUAVE=3 BRILHO_ROSTO=0.4 CAP_FROM=99 CAP_UNTIL=99
   python3 $E/renderizar_reel.py cut.mov cut_words.json $S/models/yunet.onnx master.mp4 > r.log 2>&1; tail -1 r.log)
  TOT=$(python3 -c "import json;print(json.load(open('starts.json'))['tot'])")
  FILTRO="curves=all='0/0 0.25/0.28 0.5/0.53 0.75/0.77 1/1',eq=saturation=1.06,unsharp=5:5:0.2:3:3:0" CONGELA_FIM=1.5 python3 $E/emendar_trechos.py master.mp4 /home/user/analise-conteudos/entregas/renner_${n}_TIKTOK.mp4 "[[0,$TOT,0]]" celular | tail -1
done
echo GEN_ALLDONE
