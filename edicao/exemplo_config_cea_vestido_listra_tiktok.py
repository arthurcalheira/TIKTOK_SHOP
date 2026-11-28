# C&A (28/11): vestido listrado azul 100% algodão, gravado em casa (espelho). 1º vídeo para o TikTok Shop.
# Pedido dela: seta mostrando o carrinho laranja (link do produto no canto inferior esquerdo do TikTok).
# Saíram: "vou levar meu filho pra fazer o exame", o preço falado com dúvida ("em torno de R$155, R$150") e "acho que fiz a conta certa".
# Seta (SETA|...) em 3 momentos: campeão de vendas, "o desconto vai pro carrinho" e o CTA final ("clica aqui nesse carrinho laranja").
# TikTok não tem "Comenta QUERO": o CTA é a seta.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["eu","peguei"],"Peguei"); troca(["lixo","daqui"],"vestido aqui,"); troca(["é","o"],"é")
troca(["100","%"],"100%"); troca(["c","&a"],"C&A."); troca(["a","zíper"],"zíper"); troca(["pé"],"P")
troca(["alistrado"],"listrado."); troca(["super","real"],"surreal,"); troca(["gente"],"gente,",26.0); troca(["como"],"como",26.0)
d["words"]=W
END_=d["bounds"][-1]
CTA=t(["já","corre"])
d["dest"]=[["HOOK",0,B[1],1230],
 ["100% algodão",t(["respirável"])-0.2,t(["campeão"])-0.35,1150,70],
 ["SETA|o mais vendido tá no|CARRINHO LARANJA",t(["campeão"])-0.3,t(["tamanho"])-0.1],
 ["Uso tamanho P",t(["tamanho"]),t(["zíper"])-0.1,1150,70],
 ["Zíper atrás · sem lastex",t(["zíper"]),t(["lastex"])+0.6,1150,70],
 ["Últimas horas de desconto",t(["últimas"])-0.3,B[2]-0.05,1150,70],
 ["SETA|o desconto tá no|CARRINHO LARANJA",B[2],t(["algumas"])+0.3],
 ["SETA|clica aqui no|CARRINHO LARANJA",CTA,"END"]]
d["labels"]=[]
d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:60])
print("B",[round(b,2) for b in B],"CTA",round(CTA,2),"TOT",round(d["bounds"][-1],2))
print(" ".join(w[2] for w in W))
