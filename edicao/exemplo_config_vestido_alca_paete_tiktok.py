# 18/12: vestido soltinho de alça com paetê, branco (provador) — TikTok Shop, máxima direto. Loja: Renner (ela confirmou; gancho e seta final citam a loja oficial da Renner no TikTok Shop). Peça clara: SOMBRA=1.6. Seta discreta.
# Legenda: "rosto" -> "busto", "paite" -> "paetê", "super chique" -> "super estica", "bônus" -> "bojo".
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["que"],"que",1.0); troca(["rosto"],"busto"); troca(["um","viscose"],"Uma viscose"); troca(["paite"],"paetê.")
troca(["olha"],"Olha,",13.9); troca(["alça","atrás"],"alça. Atrás,"); troca(["p"],"P,",20.0); troca(["e","super","chique"],"e super estica.")
troca(["parte","de","cima"],"A parte de cima"); troca(["bônus"],"bojo,")
d["words"]=W
d["dest"]=[["VESTIDO DE ALÇA COM PAETÊ\nna loja oficial da Renner no TikTok Shop",0,t(["porque"])-0.05,1150,72],
 ["Busto marcado com torção",t(["porque"]),t(["ele","é","soltinho"])-0.1,1150,68],
 ["Soltinho no corpo",t(["ele","é","soltinho"]),t(["uma viscose"])-0.1,1150,70],
 ["Viscose fininha com forro",t(["uma viscose"]),t(["e","o","detalhe"])-0.1,1150,68],
 ["Alça com paetê",t(["e","o","detalhe"]),t(["ele","tem","um","lastex"])-0.1,1150,70],
 ["Lastex e zíper atrás",t(["ele","tem","um","lastex"]),t(["olha"],19.3)-0.1,1150,70],
 ["Uso P · estica bastante",t(["olha"],19.3),t(["a parte de cima"])-0.1,1150,68],
 ["SETAD|confere seu tamanho aqui",t(["olha"],19.3),t(["a parte de cima"])-0.1],
 ["Bojo e forro",t(["a parte de cima"]),t(["eu","amei"])-0.1,1150,70],
 ["SETAD|tá na loja oficial da Renner aqui",t(["eu","amei"]),"END"]]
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
