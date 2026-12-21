# 21/12: vestido longo listrado sem forro (praia/resort) — TikTok Shop, máxima direto. Loja: Riachuelo (ela confirmou).
# Começo "Proposta, amigas, no toli" (incompreensível) cortado: começa em "ele de fato não tem forro". Estampa forte: SOMBRA=2.0.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["ele","de","fato"],"Ele de fato"); troca(["fogo"],"forro,"); troca(["dá","pra","gente"],"é pra gente")
troca(["no","sushanko","da","pele"],"um sutiã na cor da pele,"); troca(["no","shortinho"],"um shortinho,")
troca(["consegue"],"consegue"); troca(["atrás"],"atrás.")
d["words"]=W
d["dest"]=[["VESTIDO LONGO DA RIACHUELO\nlistrado, sem forro, pra usar com biquíni",0,t(["aqui","eu","botei"])-0.1,1150,70],
 ["Bem fluido",t(["aqui","eu","botei"]),t(["eu","tô","com"])-0.1,1150,70],
 ["Uso P · bastante tecido",t(["eu","tô","com"]),t(["e","essa","alcinha"])-0.1,1150,68],
 ["SETAD|confere seu tamanho aqui",t(["eu","tô","com"]),t(["e","essa","alcinha"])-0.1],
 ["Alcinha regulável atrás",t(["e","essa","alcinha"]),t(["mas","é","ideal"])-0.1,1150,68],
 ["Praia, resort e férias",t(["mas","é","ideal"]),"END",1150,70],
 ["SETAD|o vestido da Riachuelo tá aqui",t(["mas","é","ideal"]),"END"]]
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
