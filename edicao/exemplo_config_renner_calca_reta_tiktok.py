# Renner (29/11): trecho da calça reta premium do vídeo "conjuntos pra não errar" (IMG_1947 15,98–34,85), no formato TikTok Shop
# (repositório TIKTOK_SHOP, edicao/README.md): sem "Comenta QUERO" e sem cupom na tela; o CTA é a SETA laranja para o carrinho laranja
# (canto inferior esquerdo). Ela não fala o CTA neste trecho: a seta final fica no congelamento (CONGELA_FIM=2.0).
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
def faixa(a,b,txt,after=0.0):
    try: i=find(a,after); j=find(b,W[i][0])+len(b)-1
    except SystemExit: return
    t0,t1=W[i][0],W[j][1]; ps=txt.split(); n=len(ps)
    W[i:j+1]=[[t0+(t1-t0)*k/n,t0+(t1-t0)*(k+1)/n,w] for k,w in enumerate(ps)]
faixa(["eu","já"],["gente"],"eu já cansei de falar: a calça reta da Renner, gente,")
troca(["gente","é","uma"],"gente, é uma")
d["words"]=W
Y,T=880,70   # vídeo de calça: textos na altura da blusa, legenda 1080, sem zoom (guia)
END_=d["bounds"][-1]
d["dest"]=[["HOOK",0,t(["modelagem"])-0.1,880],
 ["Modelagem e tecido premium",t(["modelagem"])-0.1,t(["tem","um","pouco"])-0.1,Y,T],
 ["Com elastano: ajusta no corpo",t(["tem","um","pouco"])-0.1,t(["veste"])+0.2,Y,T],
 ["SETA|a calça premium tá no|CARRINHO LARANJA",t(["veste"])+0.3,t(["mais","uma"])-0.1],
 ["Look prático e rápido",t(["mais","uma"])-0.1,t(["prático"])+0.5,Y,T],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["prático"])+0.6,"END"]]
d["labels"]=[]
d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
SET=[[x[1],x[2] if x[2]!="END" else END_+3] for x in d["dest"] if x[0].startswith("SETA|")]
print("CAP_RANGES="+json.dumps([[round(a,2),round(b,2)] for a,b in SET]))
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:60])
print("TOT",round(END_,2))
print(" ".join(w[2] for w in W))
