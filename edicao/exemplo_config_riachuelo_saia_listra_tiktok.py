# 23/12: saia listrada de tricoline + top dupla face, Riachuelo × Paula Furtado (ela fala "blusa da collab"; mesma estampa do curtinho) — TikTok Shop, máxima direto.
# Legenda: "tricolinho"->tricoline, "e a vazia"->evasê, "blusa lença"->blusa lenço, "tampadinho"->estampadinho, "Plastex"->lastex. Estampa forte: SOMBRA=2.0.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
Y=1150; T="SETAD|confere seu tamanho aqui"
z=t(["zíper"]); a36=t(["e","o","tamanho"])
d["dest"]=[["SAIA LISTRADA DA RIACHUELO\nda collab com Paula Furtado",0,t(["louca"])-0.1,Y,70],
 ["Tricoline com bolso",t(["saia","listras"]),t(["com","essa","modelagem"])-0.1,Y,70],
 ["Modelagem evasê",t(["com","essa","modelagem"]),a36-0.1,Y,70],
 ["Uso 36 · zíper lateral",a36,t(["eu","acho"])-0.1,Y,70],[T,a36,t(["eu","acho"])-0.1],
 ["Com a blusa lenço",t(["você","pode"]),t(["ou","com","esse"])-0.1,Y,70],
 ["Ou com o top dupla face",t(["ou","com","esse"]),t(["dá","pra","fazer"])-0.1,Y,68],
 ["Dá pra fazer 2 conjuntos",t(["dá","pra","fazer"]),t(["essa","alcinha"])-0.1,Y,68],
 ["Alcinha de amarrar",t(["essa","alcinha"]),t(["plastex"])-0.1,Y,70],
 ["Lastex atrás",t(["plastex"]),t(["tô","usando"])-0.1,Y,70],
 ["P em cima e 36 embaixo",t(["tô","usando"]),t(["eu","amo"])-0.1,Y,70],[T,t(["tô","usando"]),t(["eu","amo"])-0.1],
 ["Várias formas de usar",t(["eu","amo"]),"END",Y,70],["SETAD|a collab tá aqui no carrinho",t(["eu","amo"]),"END"]]
troca(["louca"],"Louca",3.0); troca(["impossível"],"Impossível."); troca(["gente"],"gente,",4.6); troca(["saia","listras"],"saia listrada,"); troca(["gente"],"gente.",6.5)
troca(["tricolinho"],"tricoline,"); troca(["com","o","bolso"],"com bolso,"); troca(["com"],"com",8.2); troca(["e","a","vazia"],"evasê.")
troca(["e","o","tamanho"],"Eu uso o tamanho"); troca(["saia"],"saia.",10.5); troca(["lença"],"lenço,"); troca(["maior"],"maior,"); troca(["ou"],"ou",20.0)
troca(["tampadinho"],"estampadinho,"); troca(["estampa"],"estampa,"); troca(["quanto"],"quanto"); troca(["alcinha","a","gente"],"alcinha, gente,"); troca(["com"],"com",34.6); troca(["plastex"],"lastex")
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
