# 20/12: calça barrel rosinha estampa paisley, Riachuelo (provador) — TikTok Shop, máxima direto.
# Vídeo de calça: textos na blusa (880), legenda 1080, sem zoom. Peça clara: SOMBRA=1.6. Seta discreta.
# Legenda: "barréu" -> "barrel", "feche" -> "veste"; "anônimo" (não dá para entender) sai só da legenda.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["nossa","barréu","gente"],"Calça barrel, gente,"); troca(["estampada"],"estampada,"); troca(["rosinha"],"rosinha,"); troca(["paisley","gente"],"paisley, gente,")
troca(["linda","demais!"],"linda demais!"); troca(["linda","a","gente"],"linda, gente,"); troca(["corpo"],"corpo,"); troca(["barréu"],"barrel")
troca(["feche"],"Veste"); troca(["calça","linda"],"calça linda",22.5); troca(["rosa","mais","anônimo"],"rosa"); troca(["clarinho"],"clarinho,")
troca(["uma","regatinha"],"com regatinha,"); troca(["gente","de","manguinha"],"gente, de manguinha."); troca(["show"],"Show")
d["words"]=W
d["dest"]=[["CALÇA BARREL DA RIACHUELO\nrosinha com estampa paisley",0,2.95,880,70],
 ["Estampa paisley",2.97,t(["ela","tem"])-0.1,880,70],
 ["Modelagem maior · uso 34",t(["ela","tem"]),t(["e","olha"])-0.1,880,68],
 ["SETAD|confere seu tamanho aqui",t(["ela","tem"]),t(["e","olha"])-0.1],
 ["Barrel sem armar demais",t(["e","olha"]),t(["olha","como","veste"])-0.1,880,68],
 ["Veste bem atrás",t(["olha","como","veste"]),t(["eu","amei"])-0.1,880,70],
 ["Rosa clarinho",t(["eu","amei"]),t(["fica","super"])-0.1,880,70],
 ["Com tamanco, tênis ou regata",t(["fica","super"]),"END",880,64],
 ["SETAD|a calça tá aqui no carrinho",t(["fica","super"]),"END"]]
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
