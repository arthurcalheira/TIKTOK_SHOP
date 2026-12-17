# 17/12: blusa bordada em paetê com franjas de miçanga + calça pantalona (provador) — TikTok Shop, máxima direto. Loja: Renner (ela confirmou; gancho com a marca).
# Peça clara: SOMBRA=1.6. Seta discreta (SETAD). Legenda: "paitei" -> "paetê", "de HG" -> "degagê", "em sangas" -> "em miçangas".
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["no","paitei"],"no paetê,"); troca(["de","hg"],"degagê."); troca(["em","sangas"],"em miçangas."); troca(["tá","tudo"],"Tá tudo!")
d["words"]=W
d["dest"]=[["BLUSA BORDADA DA RENNER\ncom franjas de miçanga",0,t(["meu","deus"])-0.05,1150,72],
 ["Bordada em paetê",t(["toda","bordada"]),t(["com","decote"])-0.1,1150,70],
 ["Decote degagê",t(["com","decote"]),t(["até","aqui"])-0.1,1150,70],
 ["Bordado até na alça",t(["até","aqui"]),t(["e","tem","essas"])-0.1,1150,70],
 ["Franjas de miçanga",t(["e","tem","essas"]),t(["botei"])-0.1,1150,70],
 ["+ calça pantalona",t(["botei"]),t(["detalhe"])-0.1,1150,70],
 ["SETAD|a blusa tá aqui no carrinho",t(["tudo","que"]),t(["detalhe"])-0.1],
 ["Costas cavadas",t(["detalhe"]),t(["tô","usando"])-0.1,1150,70],
 ["Uso P · modelagem normal",t(["tô","usando"]),"END",1150,70],
 ["SETAD|confere seu tamanho aqui",t(["tô","usando"]),"END"]]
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
