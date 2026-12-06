# 06/12: vestido "de fada" branco bordado (coleção Silvia Braz × Riachuelo, pasta "Brás 2") — TikTok Shop, direto na máxima (pedido dela). Gancho com Silvia Braz × Riachuelo (pedido dela).
# Peça branca: SOMBRA=1.6. Sem CTA falado: seta no "bordado, tá divino" e no fim.
# Legenda: "nêsigas" -> "nesgas"; palavras que não dá para entender ("pera", "bichinho") saem só da legenda.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["alucinada"],"Alucinada"); troca(["fada"],"fada!"); troca(["pera"],""); troca(["nêsigas"],"nesgas")
troca(["bordado","tá"],"bordado,"); troca(["divino"],"divino"); troca(["bichinho"],""); troca(["daí","né"],"daí"); troca(["é","um","texturizado"],"É um texturizado,"); troca(["todo","bordado"],"todo bordado")
d["words"]=W
d["dest"]=[["SILVIA BRAZ × RIACHUELO\nvestido de fada",0,3.1,1150,74],
 ["Branco · também tem rosinha",3.13,t(["olha","isso"])+0.4,1150,70],
 ["Bordado em alto relevo",t(["é um texturizado"])-0.1,t(["caixa"])-0.1,1150,70],
 ["Uso P · mais decotado",t(["tô","com"]),t(["alcinha"])-0.1,1150,70],
 ["Alça fina com regulagem",t(["alcinha"]),t(["zíper"])-0.1,1150,70],
 ["Com zíper",t(["zíper"]),t(["então"])+0.1,1150,70],
 ["Nesgas assimétricas",t(["olha","o","detalhe"]),t(["e","bordado"])-0.1,1150,70],
 ["SETA|esse vestido tá no|CARRINHO LARANJA",t(["e","bordado"]),t(["essa","modelagem"])+0.6],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["mega"])-0.1,"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print(" ".join(w[2] for w in W))
