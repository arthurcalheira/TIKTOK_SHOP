# 20/12: vestido floral estilo liberty, viscose, C&A (provador) — TikTok Shop, máxima direto. Gancho e seta final citam a loja oficial da C&A (pedido dela).
# Peça clara: SOMBRA=1.6. Legenda: "as tecs"/"elastex" -> "lastex", "manda lá já até" -> "a modelagem é até".
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["viscose"],"viscose,"); troca(["super","fresco","os"],"super fresca. Os"); troca(["com","as","tecs"],"com lastex."); troca(["elastex"],"lastex")
troca(["manda","lá","já","até"],"a modelagem é até"); troca(["vestido","de","fresco"],"vestido fresco"); troca(["mais","linda"],"mais linda,",22.0)
d["words"]=W
d["dest"]=[["VESTIDO FLORAL DA C&A\nna loja oficial da C&A no TikTok Shop",0,t(["é","um","floral"])-0.05,1150,70],
 ["Floral liberty · viscose",t(["é","um","floral"]),t(["super fresca. os"])-0.1,1150,68],
 ["Babado no busto",t(["super fresca. os"]),t(["na","alcinha"])-0.1,1150,70],
 ["Alcinha com lastex",t(["na","alcinha"]),t(["esse","aqui"])-0.1,1150,70],
 ["Uso P · modelagem soltinha",t(["esse","aqui"]),t(["tem","lastex"])-0.1,1150,66],
 ["SETAD|confere seu tamanho aqui",t(["esse","aqui"]),t(["tem","lastex"])-0.1],
 ["Lastex atrás · estica bastante",t(["tem","lastex"]),t(["aquele"])-0.1,1150,64],
 ["Fresco e leve pro verão",t(["aquele"]),t(["coisa"])-0.1,1150,70],
 ["SETAD|tá na loja oficial da C&A aqui",t(["coisa"]),"END"]]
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
