# TikTok Shop (13/12, pedido dela: "e o azul, manda sozinho para TikTok"): só o vestido de tule azul marinho do vídeo C&A
# "vestidos longos custo-benefício" (IMG_3956 32,25–46,82: do "Gente, o azul dele também tá bem bonito" ao "puro suco do luxo").
# Formato TikTok Shop (tiktok_shop/edicao/README.md): sem "Comenta QUERO" e sem % na tela; SETA discreta (SETAD, pedido dela 13/12) no "puro suco do luxo" até o fim
# (congelamento de 2 s, ela não fala o CTA neste trecho). Os detalhes do modelo (tule, forro) ela falou no terracota: "os mesmos detalhes".
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    seq=[core(x) for x in seq]
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["avenhamento"],"aviamento"); troca(["luxo."],"luxo!")
d["words"]=W
Y,T=int(os.environ.get("DEST_Y","1240")),64
d["dest"]=[["VESTIDO LONGO DE TULE C&A\nlindo e custo-benefício",0,t(["pra","você","ver"])-0.05,int(os.environ.get("HOOK_Y","1080")),70],
 ["Tule todo forrado",t(["pra","você","ver"]),t(["olha","como"])-0.1,Y,T],
 ["Drapeado que disfarça a barriga",t(["olha","como"]),t(["e","dando"])-0.1,Y,T],
 ["Aviamento dourado",t(["e","dando"]),t(["tá","puro"])-0.1,Y,T],
 ["SETAD|confere seu tamanho aqui",t(["tá","puro"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print("TOT",round(d["bounds"][-1],2)); print(" ".join(w[2] for w in W))
