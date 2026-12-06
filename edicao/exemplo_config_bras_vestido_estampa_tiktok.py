# 06/12: vestido de viscose creponada estampado, coleção Silvia Braz × Riachuelo ("Braz 3"; gancho com as duas a pedido dela) — TikTok Shop, direto na máxima.  
# Peça clara: SOMBRA=1.6. Sem CTA falado: seta no "olha a cara do verão" e no fim.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["cara"],"cara"); troca(["verão"],"verão."); troca(["p"],"P,"); troca(["certinho"],"certinho,"); troca(["região"],"região.")
d["words"]=W
d["dest"]=[["SILVIA BRAZ × RIACHUELO\nvestido cara do verão",0,t(["é","uma","estampa"])-0.05,1150,72],
 ["Viscose creponada",t(["viscosa"])-0.2,t(["olha","desde"])-0.1,1150,70],
 ["Drapeado no busto",t(["drapeado"])-0.3,t(["nas","costas"])-0.1,1150,70],
 ["Costas soltinhas",t(["nas","costas"]),t(["ele","vem"])-0.1,1150,70],
 ["Pala justa com zíper",t(["ele","vem"]),t(["olha","a","cara"])-0.1,1150,70],
 ["SETA|esse vestido tá no|CARRINHO LARANJA",t(["olha","a","cara"]),t(["tô","usando"])-0.1],
 ["Uso P · modelagem normal",t(["tô","usando"]),t(["mas","por"])-0.1,1150,70],
 ["Zíper deixa certinho",t(["mas","por"]),t(["olha"],23.0)-0.05,1150,70],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["olha"],23.0),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print(" ".join(w[2] for w in W))
