# 13/12: calça wide leg de sarja branca (pasta "Sarja") — TikTok Shop, máxima direto. Pedido dela: só a parte da calça
# (saem a blusa, o macacão e o final "pede aqui embaixo / cupom"), seta DISCRETA "confere seu tamanho aqui" (SETAD|).
# Vídeo de calça: textos na blusa (880), legenda 1080, sem zoom.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["amigos"],"amigas,"); troca(["barré","ou","balum"],"barrel ou balloon,"); troca(["100","%"],"100%"); troca(["alastano"],"elastano.")
troca(["essa","aqui","foi"],"esse aqui foi"); troca(["fica","no","corpo"],"fica no corpo,")
d["words"]=W
d["dest"]=[["CALÇA WIDE LEG DE SARJA\nesgota super rápido",0,t(["ainda","vou"])-0.05,880,72],
 ["Wide leg · coringa",t(["eu","tô","com","uma"]),t(["achei"])-0.1,880,70],
 ["Modelagem um pouco menor",t(["achei"]),t(["tem","um","100"])-0.1,880,68],
 ["O 38 tem 100 cm de quadril",t(["tem","um","100"]),t(["eu","uso"])-0.1,880,66],
 ["SETAD|confere seu tamanho aqui",t(["tem","um","100"]),t(["é","100%"])-0.1],
 ["Uso 36 · aqui é o 38",t(["eu","uso"]),t(["é","100%"])-0.1,880,70],
 ["100% algodão · sem elastano",t(["é","100%"]),t(["e","olha"])-0.1,880,66],
 ["SETAD|confere seu tamanho aqui",t(["e","olha"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" ")
    if len(_ps)==1: _W2.append([_a,_b,_t]); continue
    _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:45].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
