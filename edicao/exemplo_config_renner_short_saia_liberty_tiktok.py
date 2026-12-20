# 20/12: short saia de sarja com estampa liberty, Renner (provador) — TikTok Shop, máxima direto. Gancho e seta final citam a loja oficial da Renner.
# Peça é a de baixo: textos na altura da blusa (640), legenda 780, sem zoom. Peça clara: SOMBRA=1.6. Seta discreta no tamanho e no fim.
# Legenda: "Outros dias a gente fica bem... Nenhum." (Whisper) -> "No 36 a gente fica bem curtinho." (ela fala "o trinta e seis"); "enorme/normal" -> normal.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["outros","dias"],"No 36"); troca(["bem","nenhum"],"bem curtinho.")
troca(["liberty"],"liberty,"); troca(["aqui","com"],"aqui, com")
d["words"]=W
d["dest"]=[["SHORT SAIA DE SARJA DA RENNER\nna loja oficial da Renner no TikTok Shop",0,t(["olha","a","liberty"])-0.1,640,68],
 ["Estampa liberty",t(["olha","a","liberty"]),t(["esses","botões"])-0.1,640,70],
 ["Botões na lateral",t(["esses","botões"]),t(["por","dentro"])-0.1,640,70],
 ["Por dentro é shortinho",t(["por","dentro"]),t(["tô","com"])-0.1,640,70],
 ["Uso 38 · soltinho na cintura",t(["tô","com"]),t(["mas","eu","ganho"])-0.1,640,66],
 ["SETAD|confere seu tamanho aqui",t(["tô","com"]),t(["mas","eu","ganho"])-0.1],
 ["No 38 ganho comprimento",t(["mas","eu","ganho"]),t(["no 36"])-0.1,640,68],
 ["No 36 fica mais curtinho",t(["no 36"]),t(["mas","tá"])-0.1,640,68],
 ["Uma graça demais",t(["mas","tá"]),"END",640,70],
 ["SETAD|tá na loja oficial da Renner aqui",t(["mas","tá"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" ")
    if len(_ps)==1: _W2.append([_a,_b,_t]); continue
    _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
