# 06/12 (pasta "Meus"): vestido curto de paetê areia, decote degagê — TikTok Shop, máxima direto. Peça clara: SOMBRA=1.6.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["conjunto","nesse","paetei","também"],"conjunto nesse paetê e também"); troca(["dhg"],"degagê."); troca(["ficam","curtos","aceitável"],"Ficou um curto aceitável,")
troca(["paetê","a","cor"],"paetê, a cor"); troca(["areia","lindíssimo"],"areia, lindíssimo")
d["words"]=W
d["dest"]=[["VESTIDO CURTO DE PAETÊ\nbrilha quando a luz bate",0,2.9,1150,72],
 ["Decote degagê",3.0,t(["até","achei"])-0.1,1150,70],
 ["Uso P · curto na medida",t(["até","achei"]),t(["olha","quando"])-0.1,1150,70],
 ["SETA|esse vestido tá no|CARRINHO LARANJA",t(["olha","quando"]),t(["e","o"],15.0)-0.1],
 ["Paetê cor areia",t(["e","o"],15.0),t(["maravilhoso"])-0.1,1150,70],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["maravilhoso"]),"END"]]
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
