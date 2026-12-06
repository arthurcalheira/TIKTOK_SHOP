# 06/12 (pasta "Meus"): calça pantalona + blusa curtinha de manga armada — TikTok Shop, máxima direto.
# Vídeo de calça: textos na blusa (880), legenda 1080, sem zoom. Saiu o "e é isso aí" do fim; "maquinetado" (não dá para entender) sai só da legenda.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["uma"],"Uma"); troca(["40"],"40,"); troca(["marcado","todo","maquinetado"],"marcado,"); troca(["tirar"],"tirar,")
troca(["look","lindo","e","super","presente"],"look lindo e super presença.")
d["words"]=W
d["dest"]=[["CALÇA PANTALONA\n+ blusa de manga armada",0,2.7,880,72],
 ["Provei a 40 · uso 36",2.73,t(["com","essa","parte"])-0.1,880,70],
 ["Blusa curtinha · manga armada",t(["com","essa","parte"]),t(["olha","o","busto"])-0.1,880,64],
 ["SETA|o look tá no|CARRINHO LARANJA",t(["olha","o","busto"]),t(["então","dá"])-0.1],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["então","dá"]),"END"]]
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
