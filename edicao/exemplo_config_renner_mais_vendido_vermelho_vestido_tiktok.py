# 18/12: vestido mais vendido da Renner no vermelho, VESTIDO (provador) — TikTok Shop, máxima direto. Seta discreta.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["tá"],"tá",13.0); troca(["poliamide","chica"],"poliamida, estica"); troca(["vida"],"vida inteira."); troca(["tem","esse","tamanho"],"tem teu tamanho")
troca(["gente"],"gente,",30.4); troca(["super","disfarça"],"super disfarça"); troca(["atrás"],"atrás,",34.5)
d["words"]=W
d["dest"]=[["VESTIDO MAIS VENDIDO DA RENNER\nagora no vermelho",0,t(["esse","vestido"])-0.05,1150,70],
 ["Campeão de vendas do site",t(["esse","vestido"]),t(["todas"])-0.1,1150,68],
 ["Esgota mega rápido",t(["todas"]),t(["eu","pego"])-0.1,1150,70],
 ["Uso M · fica mais soltinho",t(["eu","pego"]),t(["mas","é"])-0.1,1150,66],
 ["SETAD|confere seu tamanho aqui",t(["eu","pego"]),t(["mas","é"])-0.1],
 ["Poliamida · estica",t(["mas","é"]),t(["nessa","região","aqui","da"])-0.1,1150,70],
 ["Ombreira estruturada",t(["nessa","região","aqui","da"]),t(["e","esse","drapeado"])-0.1,1150,70],
 ["Drapeado disfarça a barriga",t(["e","esse","drapeado"]),t(["e","olha"])-0.1,1150,66],
 ["SETAD|esse vestido tá aqui no carrinho",t(["e","olha"]),t(["então"])-0.1],
 ["Peça pra vida inteira",t(["maravilhosa"]),t(["então"])-0.1,1150,70],
 ["SETAD|confere seu tamanho aqui",t(["então"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" ")
    if len(_ps)==1: _W2.append([_a,_b,_t]); continue
    _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
