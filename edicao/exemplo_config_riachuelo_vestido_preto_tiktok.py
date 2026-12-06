# Riachuelo (06/12): vestido mais vendido da Riachuelo, cor nova preta (corredor de espelhos) — TikTok Shop, direto na máxima.
# Saíram: o 2º "por que será", 17 s sem fala (troca de roupa), "super casa", a tentativa repetida ("mas, gente, olha esse aqui. Não, de novo"),
# o "não estica tanto o P" (ela repete melhor logo depois) e o final que anuncia o vermelho (ele não aparece neste arquivo).
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["entra"],"Entra"); troca(["lá","as","tecs"],"lastex"); troca(["olha","gente"],"Olha, gente,"); troca(["arrumada"],"arrumada,"); troca(["noturna"],"noturna,")
troca(["combina"],"combina."); troca(["estou","com","m"],"Tô com o M"); troca(["agora"],"agora,",28.0); troca(["esse","acordo"],"essa cor.")
d["words"]=W
d["dest"]=[["VESTIDO MAIS VENDIDO DA RIACHUELO\nentra cor nova e esgota rápido",0,t(["entra"])-0.05,1150,70],
 ["Cor nova: preto",t(["mais","nova"]),t(["olha","isso"])-0.05,1150,70],
 ["Tricoline",t(["olha","isso"]),t(["com","esse","decote"])-0.1,1150,70],
 ["Decote coração",t(["com","esse","decote"]),t(["com","tecido"])-0.1,1150,70],
 ["Tecido duplo em cima",t(["com","tecido"]),t(["ele","tem","lastex"])-0.05,1150,70],
 ["Lastex atrás · alça com ajuste",t(["ele","tem","lastex"]),t(["olha","como"])-0.1,1150,66],
 ["Tem bolso",t(["além"]),t(["olha, gente"])-0.1,1150,70],
 ["SETA|esse vestido tá no|CARRINHO LARANJA",t(["olha, gente"]),t(["tô com o m"])-0.1],
 ["Provei o M · ideal P",t(["tô com o m"]),t(["então"],34.0)-0.1,1150,70],
 ["Elástico estica pouco",t(["então"],34.0),t(["mas","é"],37.0)-0.1,1150,70],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["mas","é"],37.0),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print(" ".join(w[2] for w in W))
