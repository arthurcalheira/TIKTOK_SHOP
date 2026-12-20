# 20/12: calça barrel rosinha paisley Riachuelo, 2ª gravação (IMG_4917 abertura com sacola + IMG_4920 prova) — TikTok Shop, SEM "comenta" e SEM cupom.
# Cortes: B 34,0-46,5 (blusa de manguinha / "com a reg..." abandonado / "fica lindíssimo" repetido) e tudo depois de "que maravilhosa".
# Calça: destaques 880, legenda 1080, sem zoom; na abertura (calça na mão) a legenda sobe (CAP_RANGES). Peça clara: SOMBRA=1.6.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["barréu"],"barrel"); troca(["barrel,"],"barrel,"); troca(["barrel"],"barrel",9.0)
troca(["só","que","tamanho"],"Tô com tamanho"); troca(["rosa","da","noni"],"rosa"); troca(["paisley"],"paisley,")
troca(["modelagem","barrel"],"Modelagem barrel,")
d["words"]=W
for w in W:
    if w[2] in ("Barrel","Barrel,"): w[2]=w[2].lower()
    if w[2]=="Paisley,": w[2]="paisley,"
d["dest"]=[["A CALÇA BARREL QUE ESGOTOU\nagora estampada, na Riachuelo",0,4.4,860,70],
 ["Modelagem barrel",7.69,t(["primeiro"])-0.1,860,70],
 ["Formato barrel na perna",t(["primeiro"]),t(["mas","não","ficou"])-0.1,860,68],
 ["Sem ficar ampla demais",t(["mas","não","ficou"]),t(["e","veste"])-0.1,860,68],
 ["Veste lindo atrás",t(["e","veste"]),t(["tô com tamanho"])-0.1,860,70],
 ["Uso 34 · modelagem ampla",t(["tô com tamanho"]),t(["e","tá","incrível"])-0.1,860,68],
 ["SETAD|confere seu tamanho aqui",t(["tô com tamanho"]),t(["e","tá","incrível"])-0.1],
 ["Estampa paisley",t(["e","tá","incrível"]),t(["olha","no","rosinha"])-0.1,860,70],
 ["Rosa bem clarinho",t(["olha","no","rosinha"]),t(["fica","super","legal"])-0.1,860,70],
 ["Com regata ou manguinha",t(["fica","super","legal"]),t(["com","tamanco"])-0.1,860,66],
 ["Com tamanco ou tênis",t(["com","tamanco"]),"END",860,68],
 ["SETAD|a calça tá aqui no carrinho",t(["com","tamanco"]),"END"]]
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
