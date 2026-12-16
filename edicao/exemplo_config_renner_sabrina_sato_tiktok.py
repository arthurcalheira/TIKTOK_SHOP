# 16/12: vestido curtinho bordado em pedrarias, collab Sabrina Sato × Renner (provador) — TikTok Shop, máxima direto.
# Peça branca: SOMBRA=1.6. Seta discreta (SETAD). Legenda: "estima um pétala" -> "imita uma pétala" (decote pétala).
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["colab"],"collab"); troca(["cortinho"],"curtinho"); troca(["santos"],"Sato,"); troca(["forrado","ele"],"forrado ele."); troca(["estima","um","pétala"],"imita uma pétala"); troca(["a","zíper"],"zíper"); troca(["curtinho"],"curtinha.",14.0)
d["words"]=W
TT=lambda *a: t(list(a))
d["dest"]=[["SABRINA SATO × RENNER\ncurtinho bordado em pedrarias",0,3.25,1150,72],
 ["Bordado em pedrarias",3.3,t(["ele","tem"])-0.1,1150,70],
 ["Decote pétala",t(["ele","tem"]),t(["atrás"])-0.1,1150,70],
 ["Zíper e amarração nas costas",t(["atrás"]),t(["então"])-0.1,1150,64],
 ["Uso P · mais curtinho",t(["então"]),t(["detalhe"],13.0)-0.1,1150,70],
 ["SETAD|confere seu tamanho aqui",t(["então"]),t(["detalhe"],13.0)-0.1],
 ["Todo forrado",t(["detalhe"],13.0),"END",1150,70],
 ["SETAD|o vestido tá aqui no carrinho",t(["detalhe"],13.0),"END"]]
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
