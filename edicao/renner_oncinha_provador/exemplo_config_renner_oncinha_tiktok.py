# Renner (15/12): vestido curtinho de oncinha, provador COM FALA no formato TikTok Shop (IMG_4615, Drive 1xts7XByASQs7AvYOdI5IV4J2tG__wA23).
# Sem "Comenta QUERO" e sem % na tela; gancho hook.png ("vestido curtinho|de oncinha" + RENNER) em 1190; SETAD do "lindíssimo" ao fim.
# Troca que muda o número de palavras é espalhada no tempo, palavra por palavra (legenda não vira uma linha longa).
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    seq=[core(x) for x in seq]
    try: i=find(seq,after)
    except SystemExit: print("troca faltou",seq); return
    a,b=W[i][0],W[i+len(seq)-1][1]; nv=novo.split(); n=len(nv); dt=(b-a)/max(n,1)
    W[i:i+len(seq)]=[[round(a+k*dt,3),round(a+(k+1)*dt,3),w] for k,w in enumerate(nv)]
TROCA=[(["aqui","na","alcinha,","gente?"],"aqui, gente?"),(["tô","contando","lá","em","pé."],"Tô com tamanho P."),(["o","pé","ficou"],"O P ficou"),
 (["ficou","cremito.","perfeito."],"ficou o caimento perfeito."),(["gente,","ele","é","bem","encorpado","o","tecido."],"Gente, o tecido é bem encorpado.")]
for s,n in TROCA: troca(s,n)
d["words"]=W
TOT=d["bounds"][-1]; END=W[-1][1]
def tt(seq,after=0.0,dflt=0.0):
    try: return t([core(s) for s in seq],after)
    except SystemExit: print("faltou",seq); return dflt
H=tt(["tô","com"])-0.1
Y,T=1240,64
def D(txt,a,b): return [txt,a,b,Y,T]
SET=[[tt(["tá","lindíssimo"]),99]]   # 1ª seta (no "tamanho P") saiu: brigava com o destaque "Usei P"
d["dest"]=[["HOOK",0,H,int(os.environ.get("HOOK_Y","1190"))],
 D("Usei P · ótimo no comprimento",tt(["o","p"])-0.2,tt(["até"])-0.1),
 D("Tecido encorpado",tt(["tecido"])-0.3,tt(["aqui","a","gente"])-0.1),
 D("Amarração na frente",tt(["amarração"])-0.3,tt(["zíper"])-0.1),
 D("Zíper na lateral",tt(["zíper"])-0.1,tt(["caimento"])),
 D("Com sandália ou rasteirinha",tt(["sandalinha,"])-0.4,tt(["tá","lindíssimo"])-0.1),
 ["SETAD|confere seu tamanho aqui",SET[0][0],"END"]]
fim=H
for x in d["dest"][1:]:
    if "|" in x[0]: continue
    x[1]=max(x[1],fim+0.05); fim=x[2]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:60])
print("CAP_FROM=%.2f END=%.2f TOT=%.2f"%(H,END,TOT)); print("CAP_RANGES="+json.dumps([[round(a,2),round(b,2)] for a,b in SET]))
print(" ".join(w[2] for w in W))
