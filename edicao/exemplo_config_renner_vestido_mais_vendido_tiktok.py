# 15/12: vestido mais vendido da Renner (vinho, ombreira, franzido na barriga) — TikTok Shop, máxima direto.
# Gancho pedido por ela: mais vendido da Renner + menor preço na loja oficial da Renner no TikTok Shop. Seta discreta (SETAD), estilo que ela pediu em 13/12.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["é","novamente"],"Novamente,"); troca(["pé"],"P"); troca(["franguidinho"],"franzidinho")
troca(["a","gente","veste","incrivelmente"],"Gente, veste incrivelmente"); troca(["bem","lindíssimo"],"bem. Lindíssimo!")
troca(["fora","que","a","cor","também","tchau"],"E fora que a cor também tá bela.")
d["words"]=W
d["dest"]=[["VESTIDO MAIS VENDIDO DA RENNER\nmenor preço na loja oficial do TikTok Shop",0,t(["e","eu","vim"])-0.05,1150,68],
 ["Toque geladinho",t(["novamente"]),t(["ele","tem","ombreira"])-0.1,1150,70],
 ["Com ombreira",t(["ele","tem","ombreira"]),t(["esse","aqui"])-0.1,1150,70],
 ["Provei o M · também serve o P",t(["esse","aqui"]),t(["e","ele","não"])-0.1,1150,64],
 ["SETAD|confere seu tamanho aqui",t(["esse","aqui"]),t(["e","ele","não"])-0.1],
 ["Franzido disfarça a barriga",t(["e","ele","não"]),t(["gente, veste incrivelmente"])-0.1,1150,66],
 ["SETAD|menor preço tá aqui no carrinho",t(["gente, veste incrivelmente"]),"END"]]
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
