# TikTok Shop (13/12): vestidos de tule C&A, TERRACOTA + AZUL, do Reels "vestidos longos custo-benefício".
# 1ª versão era só o azul; ela: "coloca o terracota, porque eu expliquei mais no terracota e no azul eu só mostrei".
# IMG_3955 17,3–55,55 (terracota, até "olha aqui tudo que tá") + IMG_3956 26,3–46,82 (azul, do "olha, eu corri pra pegar o azul" ao "puro suco do luxo").
# Formato TikTok Shop: sem "Comenta QUERO" e sem % na tela. Seta DISCRETA (SETAD, pedido dela 13/12) no "tamanho P" e no fim
# (congelamento de 2 s; ela não fala o CTA). Gancho em texto no meio (1080), destaques 1240, legenda 1440 (960 durante a seta).
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    seq=[core(x) for x in seq]
    try: i=find(seq,after)
    except SystemExit: print("troca faltou",seq); return
    nv=novo.split()
    if len(nv)==len(seq):
        for k,w in enumerate(nv): W[i+k][2]=w
    else: W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
for a_,b_ in [(["aqui","ele","tem","outras","cores","mas"],"aqui. Ele tem outras cores, mas"),(["terracota","gente,"],"terracota. Gente,"),
 (["tule","todo"],"tule. Todo"),(["desfaça"],"disfarça"),(["túnel"],"tule"),(["bolsa...","que","é","rima"],"bolsa chiquérrima"),
 (["olha","que...","tudo"],"Olha aqui tudo"),(["olham"],"olha"),(["avenhamento"],"aviamento"),(["luxo."],"luxo!")]: troca(a_,b_)
d["words"]=W
END_=d["bounds"][-1]
Y,T=int(os.environ.get("DEST_Y","1240")),64
d["dest"]=[["VESTIDO LONGO DE TULE C&A\nlindo e custo-benefício",0,t(["mas","a","cor"])-0.05,int(os.environ.get("HOOK_Y","1080")),70],
 ["Terracota · tem outras cores",t(["mas","a","cor"]),t(["ele","é","todo"])-0.1,Y,T],
 ["Todo em tule e forrado",t(["ele","é","todo"]),t(["tem","detalhes"])-0.1,Y,T],
 ["Drapeado que disfarça a barriga",t(["olha","drapeadinho"]),t(["esse","aviamento"])-0.1,Y,T],
 ["Aviamento dourado de caracol",t(["esse","aviamento"]),t(["esse","daqui"])-0.1,Y,T],
 ["SETAD|confere seu tamanho aqui",t(["esse","daqui"]),t(["mas","esse"])-0.1],
 ["Tule mais sequinho",t(["mas","esse"]),t(["olha","a","modelagem"])-0.1,Y,T],
 ["Bolsa de concha",t(["bolsa chiquérrima"])-0.3,B[1]-0.1,Y,T],
 ["Também em azul",B[1]+0.1,B[1]+4.6,Y,T],
 ["Mesmos detalhes do terracota",t(["os","mesmos"]),t(["e","dando"])-0.1,Y,T],
 ["Aviamento dourado",t(["e","dando"]),t(["tá","puro"])-0.1,Y,T],
 ["SETAD|confere seu tamanho aqui",t(["tá","puro"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
SET=[[round(x[1],2),round(x[2],2) if x[2]!="END" else 99] for x in d["dest"] if x[0].startswith("SETA")]
print("CAP_RANGES="+json.dumps(SET))
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print("B",[round(b,2) for b in B],"TOT",round(END_,2)); print(" ".join(w[2] for w in W))
