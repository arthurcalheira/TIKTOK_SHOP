# 06/12 (pasta "Meus"): macacão vermelho sem alça — TikTok Shop, máxima direto. Saiu "se eu não me engano, deixa eu confirmar" e o 1º "38".
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["andando","nesse","charme"],"dando esse charme."); troca(["o","38"],"o 38,"); troca(["alaçano"],"elastano")
troca(["tá","perfeita","simplesmente","amei","meu","corpo","lindo"],"tá perfeita, simplesmente amei no corpo, lindo.")
d["words"]=W
d["dest"]=[["MACACÃO SEM ALÇA\ncom silicone que não deixa cair",0,2.7,1150,72],
 ["Parte de cima dobrada",2.72,t(["tem","aquele"])-0.1,1150,70],
 ["Silicone que segura",t(["tem","aquele"]),t(["esse","aqui"])-0.1,1150,70],
 ["Provei o 38 · fica soltinho",t(["esse","aqui"]),t(["olha","como"])-0.1,1150,66],
 ["SETA|esse macacão tá no|CARRINHO LARANJA",t(["olha","como"]),t(["ele","é","um"])-0.1],
 ["Crepe com elastano",t(["ele","é","um"]),t(["a","cor"])-0.1,1150,70],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["a","cor"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:   # troca com várias palavras vira várias palavras (legenda de 3 em 3, sem linha longa)
    _ps=_t.split(" ")
    if len(_ps)==1: _W2.append([_a,_b,_t]); continue
    _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:45].replace(chr(10),' / '))
print(" ".join(w[2] for w in W))
