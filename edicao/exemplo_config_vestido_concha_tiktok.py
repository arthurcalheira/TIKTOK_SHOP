# 29/11: vestido Renner estampa de concha (ela pediu a loja no gancho) (provador, selfie no espelho) — TikTok Shop, direto na máxima (pedido dela).
# Peça clara: SOMBRA=1.6. Sem CTA falado: seta no meio (alça) e no fim (desde "eu amei demais").
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["amiguinhos"],"amigas,"); troca(["isso!"],"isso,"); troca(["tá","muito","lindo"],"tá muito lindo,",11.0)
troca(["corpo"],"corpo,"); troca(["p"],"P,"); troca(["eu","amei"],"e eu amei"); troca(["isso"],"isso,",21.0); troca(["lindíssimo!"],"lindíssimo!")
d["words"]=W
d["dest"]=[["VESTIDO RENNER PRO RÉVEILLON\ne pra usar muito depois",0,t(["é","uma","estampa"])-0.05,1150,74],
 ["Estampa neutra · dourado",t(["estampa"])-0.1,t(["sabe"])+0.4,1150,70],
 ["SETA|esse vestido tá no|CARRINHO LARANJA",t(["essa","alça"])-0.3,t(["ajuste"])-0.1-0.1],
 ["Alça com ajuste",t(["ajuste"])-0.1,t(["então"])+0.2,1150,70],
 ["Modelagem slip dress",t(["modelagem"])-0.1,t(["tem","tecido"])-0.1,1150,70],
 ["Tecido duplo no busto",t(["tem","tecido"]),t(["escândalo"]),1150,70],
 ["Uso tamanho P",t(["tô","usando"])-0.1,t(["e eu amei"])-0.1,1150,70],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["e eu amei"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print(" ".join(w[2] for w in W))
