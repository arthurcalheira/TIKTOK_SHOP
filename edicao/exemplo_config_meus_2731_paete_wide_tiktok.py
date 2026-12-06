# 06/12 (pasta "Meus"): blusa de paetê dourado com ombreira + calça wide leg com pregas — TikTok Shop, máxima direto.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["p","modelagem","normal"],"P, modelagem normal."); troca(["calça"],"calça perfeita,",28.0); troca(["com","essa","blusa"],"com essa blusa,",28.5); troca(["para","a","gente"],"pra gente")
d["words"]=W
d["dest"]=[["BLUSA DE PAETÊ + WIDE LEG\no look arraso pra festa e pra vida",0,2.7,1150,70],
 ["Paetê dourado · ombreira",2.72,t(["então","dá"])-0.1,1150,70],
 ["Tem forro · não pinica",t(["ela","tem","forro"]),t(["tô","com","tamanho"])-0.1,1150,70],
 ["Blusa: uso P",t(["tô","com","tamanho"]),t(["e","tô"])-0.1,1150,70],
 ["Wide leg com pregas",t(["é","um","wide"]),t(["tô","com","a"])-0.1,1150,70],
 ["Calça: provei 38 · ideal 36",t(["tô","com","a"]),t(["olha","gente"],25.0)-0.1,1150,64],
 ["SETA|o look tá no|CARRINHO LARANJA",t(["olha","gente"],25.0),t(["com essa blusa"])-0.1],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["com essa blusa"]),"END"]]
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
