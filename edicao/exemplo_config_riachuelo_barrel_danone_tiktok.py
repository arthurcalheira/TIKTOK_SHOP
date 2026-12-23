# 23/12: calça barrel rosinha danone Riachuelo (em casa) — TikTok Shop, máxima direto. Do vlog do dia ficou SÓ a parte da calça (fora: shopping, filho, maquiagem, blusa da C&A).
# Calça e enquadramento baixo: destaques 480, legenda 600 (na blusa), sem zoom. SOMBRA=1.6.
# "da Nune / da Noni / mais anônimo" do Whisper = "danone" (rosinha danone).
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
Y=480
d["dest"]=[["CALÇA BARREL DA RIACHUELO\nrosinha danone com estampa paisley",0,t(["ela","é","da"])-0.1,Y,70],
 ["Modelagem barrel",t(["ela","é","da"]),t(["e","estampadinha"])-0.1,Y,70],
 ["Estampa paisley",t(["e","estampadinha"]),t(["olha","como"])-0.1,Y,70],
 ["Veste lindo atrás",t(["olha","como"]),t(["eu","achei"])-0.1,Y,70],
 ["Modelagem grande",t(["eu","achei"]),t(["geralmente"])-0.1,Y,70],
 ["Uso 36 · nessa fui de 34",t(["geralmente"]),t(["ficou","bom"])-0.1,Y,68],
 ["SETAD|confere seu tamanho aqui",t(["eu","achei"]),t(["ficou","bom"])-0.1],
 ["Ficou uma graça",t(["ficou","bom"]),"END",Y,70],["SETAD|a calça tá aqui no carrinho",t(["ficou","bom"]),"END"]]
troca(["linda"],"linda,"); troca(["da","nune"],"danone."); troca(["riachuel","a","gente","chama","barrel"],"Riachuelo, gente, é uma barrel.")
troca(["linda"],"linda,",6.0); troca(["quero"],"Aquela"); troca(["vejo"],"veste,"); troca(["atrás"],"atrás,"); troca(["lindíssima"],"lindíssima,")
troca(["tô","com","a","tamanho"],"tô com o tamanho"); troca(["essas","calças"],"essa calça,"); troca(["melhor"],"melhor,"); troca(["olha","certinho"],"olha, certinha.")
troca(["ficou","bom","né","graça"],"Ficou uma graça")
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
