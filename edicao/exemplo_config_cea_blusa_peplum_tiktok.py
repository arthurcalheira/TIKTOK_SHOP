# 17/12: blusa peplum sem alça de laise da C&A + wide leg C&A (provador) — TikTok Shop, máxima direto. Peça clara: SOMBRA=1.6. Seta discreta.
# Legenda: "lese" -> "laise", "purple" -> "peplum", "tá laçando" -> "tem elastano".
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["lese"],"laise,"); troca(["tem","forro"],"tem forro"); troca(["lese","está"],"laise tá"); troca(["purple"],"peplum,")
troca(["da","c","a"],"da C&A,"); troca(["leg"],"leg",16.0); troca(["isso","aqui","tá","laçando"],"tem elastano"); troca(["composição"],"composição,")
d["words"]=W
d["dest"]=[["BLUSA PEPLUM DA C&A\nsem alça, de laise",0,t(["sem","alça"])-0.05,1150,72],
 ["Peplum sem alça · laise",t(["sem","alça"]),t(["tem forro"])-0.1,1150,68],
 ["Tem forro",t(["tem forro"]),t(["a","laise tá"])-0.1,1150,70],
 ["Laise de ótima qualidade",t(["a","laise tá"]),t(["tem","lastex"])-0.1,1150,68],
 ["Lastex atrás",t(["tem","lastex"]),t(["ela","tem"])-0.1,1150,70],
 ["Outras cores: branca e azul",t(["ela","tem"]),t(["tá","muito"])-0.1,1150,66],
 ["SETAD|a blusa tá aqui no carrinho",t(["tá","muito"]),t(["tô","com"])-0.1],
 ["+ wide leg C&A · uso 36",t(["tô","com"]),t(["e","olha"])-0.1,1150,68],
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
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
