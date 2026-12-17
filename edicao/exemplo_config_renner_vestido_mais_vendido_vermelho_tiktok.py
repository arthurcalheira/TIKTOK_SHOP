# 17/12: vestido mais vendido da Renner chegando no vermelho (ela segura no cabide, na loja) — TikTok Shop, máxima direto.
# Quando ela diz "vou colocar uma foto do bordô que eu já provei": foto dela com o bordô recortada (rembg u2net_human_seg ∪ isnet, maior figura)
# como ADESIVO à direita (lado oposto ao vestido do cabide). Textos no teto (y=300), legenda 1340. Seta discreta no fim.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["rendidos"],"vendidos"); troca(["renner"],"Renner,"); troca(["maravilhosa"],"maravilhosa."); troca(["vermelho"],"vermelho!")
troca(["uma","modelagem","incrível"],"Modelagem incrível,"); troca(["shopping","que","dá","rir","né"],"Shop aqui da Renner."); troca(["laranja"],"laranja,")
troca(["se","ainda"],"ainda"); troca(["tamanho"],"tamanho"); troca(["aproveitar"],"aproveitar.")
d["words"]=W
ADES=os.environ.get("ADESIVO_PNG","adesivo.png")
d["dest"]=[["VESTIDO MAIS VENDIDO DA RENNER\nacabou de chegar no vermelho",0,t(["acabou","de","chegar"])-0.1,300,68],
 ["Agora no vermelho",t(["acabou","de","chegar"]),t(["sabe"])-0.1,300,70],
 ["Veste super bem",t(["sabe"]),t(["vou","até"])-0.1,300,70],
 ["Eu com o bordô",t(["vou","até"]),t(["e","acabou"])-0.1,300,70],
 ["ADESIVO|%s|690"%ADES,t(["vou","até"]),t(["e","acabou"])-0.1,1160],
 ["SETAD|confere seu tamanho aqui",t(["e","acabou"]),"END"]]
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
