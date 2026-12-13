# Renner (08/12): calça wide leg branca — versão TIKTOK SHOP do Reels de 07/12 (exemplo_config_renner_wide_leg.py), pedido dela:
# "faz o final agora com TikTok Shop para postar lá". Mesma abertura (IMG_3415) e mesma fala da calça (IMG_3419) até "...guarda-roupa.";
# o CTA do Reels ("já corre... comenta aqui QUERO... cupom") sai e entra o take do TikTok (IMG_3420, 2ª tentativa: "Amiga, se quiser o
# link, pega aqui no carrinho laranja pra você aproveitar o desconto que está disponível. Aproveita, beijos").
# Formato TikTok Shop (tiktok_shop/edicao/README.md): SETA laranja para o carrinho, sem "Comenta QUERO", sem cupom e sem % na tela.
# Vídeo de calça: SEM_ZOOM, destaques na regata (y=860), legenda 1000 (960 durante a seta).
# Blocos (bf.json): 0 abertura | 1 calça no corpo | 2 CTA do TikTok
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    seq=[core(x) for x in seq]
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
TROCA={"elaçano":"elastano","laçando":"elastano","mudalagem":"modelagem","sarra":"Renner"}
for x in W:
    c=x[2].strip(".,!?").lower()
    if c in TROCA:
        n=TROCA[c]; o=x[2].strip(".,!?"); x[2]=x[2].replace(o,n)
troca(["press","ponto,"],"pesponto,"); troca(["press","ponto"],"pesponto"); troca(["100","%"],"100%"); troca(["dessa","coisa,"],"dessa calça,")
troca(["guarda","-roupa."],"guarda-roupa."); troca(["para","você"],"pra você"); troca(["laranja"],"laranja,")
W[:]=[x for x in W if not (core(x[2])=="ah" and abs(x[0]-B[2])<0.4)]   # "Ah," solto no começo do take do TikTok
k=min(range(len(W)),key=lambda i:abs(W[i][0]-B[2])); W[k][2]=W[k][2][0].upper()+W[k][2][1:]
d["words"]=W
Y,T=int(os.environ.get("DEST_Y","860")),64   # na regata (a cintura da calça fica em y≈1080–1140)
def tt(seq,after,dflt):
    try: return t([core(x) for x in seq],after)
    except SystemExit: print("faltou",seq); return dflt
CTA=B[2]; END_=d["bounds"][-1]
HK=tt(["chegou"],0,B[1])-0.05   # ela tira a calça da sacola aqui
d["dest"]=[["HOOK",0,HK,int(os.environ.get("HOOK_Y","1150"))],
 ["Wide leg: já alonga",tt(["wide"],B[1],B[1]+1)-0.3,tt(["alonga"],B[1],B[1]+4)+0.6,Y,T],
 ["Recortes nas laterais e atrás",tt(["recortes"],B[1],B[1]+5)-0.5,tt(["esguia"],B[1],B[1]+12)+0.4,Y,T],
 ["Barra desfiada",tt(["barrado"],B[1],B[1]+12)-0.4,tt(["desconstruído"],B[1],B[1]+15)+0.5,Y,T],
 ["Pesponto aparente",tt(["região"],B[1],B[1]+15)-0.4,tt(["calça"],B[1],B[1]+19)+0.4,Y,T],
 ["Combina com tudo",tt(["facilidade"],B[1],B[1]+19)-0.4,tt(["ela"],tt(["fica","muito","bem"],B[1],B[1]+24),B[1]+25)+0.4,Y,T],
 ["100% algodão · sem elastano",tt(["100%"],B[1],B[1]+25)-0.3,tt(["composição"],B[1],B[1]+28)+0.5,Y,T],
 ["Usei 36 · prefiro 38",tt(["tamanho","36"],B[1],B[1]+29)-0.3,tt(["dela"],tt(["38"],B[1],B[1]+33),B[1]+34)+0.4,Y,T],
 ["Modelagem pequena",tt(["modo","geral"],B[1],B[1]+34)-0.4,tt(["menor"],B[1],B[1]+37)+0.8,Y,T],
 ["SETA|a wide leg viral tá no|CARRINHO LARANJA",tt(["olha","como","veste"],B[1],CTA-6)-0.1,CTA-0.1],
 ["SETA|clica aqui no|CARRINHO LARANJA",CTA,"END"]]
fim=0.0
for x in d["dest"]:
    if x[0]=="HOOK" or "|" in x[0]: continue
    x[1]=max(x[1],fim+0.05,B[1]+0.3); x[2]=min(x[2],x[1]+5.0,CTA-0.1); fim=x[2]
d["labels"]=[]
d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
SET=[[x[1],x[2] if x[2]!="END" else END_+3] for x in d["dest"] if x[0].startswith("SETA|")]
print("CAP_RANGES="+json.dumps([[round(a,2),round(b,2)] for a,b in SET]))
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:60])
print("B",[round(b,2) for b in B],"CTA",round(CTA,2),"TOT",round(d["bounds"][-1],2))
print(" ".join(w[2] for w in W))
