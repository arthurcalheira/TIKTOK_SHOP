# 18/12: blusa poá amarelo manteiga Renner + calça cargo acetinada (provador) — TikTok Shop, máxima direto. Seta discreta. Peça clara: SOMBRA=1.6.
# Legenda: "rosto" -> "busto", "poar" -> "poá", "lá as tags" -> "lastex", "o look que a gente ficou" -> "o look, gente, ficou".
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["calça"],"calça",9.9); troca(["muito"],"muito",19.5); troca(["acenturada"],"acinturada"); troca(["acetinado"],"acetinada.",15.5); troca(["acetinado"],"O acetinado",16.3)
troca(["gente","manteiguinha"],"gente, manteiguinha"); troca(["poar"],"poá"); troca(["a","gente","longa"],"gente, longa"); troca(["rosto"],"busto")
troca(["lá","as","tags"],"Lastex"); troca(["o","look","que","a","gente","ficou"],"O look, gente, ficou"); troca(["perfeito"],"perfeito,"); troca(["disse"],"disse?")
d["words"]=W
d["dest"]=[["BLUSA POÁ DA RENNER\n+ calça cargo acetinada",0,t(["eu","nunca","tive"])-0.05,1150,72],
 ["Calça cargo acetinada",t(["eu","nunca","tive"]),t(["sabe","quando"])-0.1,1150,70],
 ["Cetim + bolso cargo",t(["o acetinado"]),t(["e","gente"],18.5)-0.1,1150,70],
 ["SETAD|a blusa tá aqui no carrinho",t(["principalmente"]),t(["com","esse","amarelo"])-0.1],
 ["Poá amarelo manteiga",t(["com","esse","amarelo"]),t(["dando","match"])-0.1,1150,70],
 ["Manga longa com laço",t(["a","manguinha"]),t(["o","busto"])-0.1,1150,70],
 ["Efeito corset · sem barbatana",t(["o","busto"]),t(["elástico"])-0.1,1150,64],
 ["Elástico na manga · lastex atrás",t(["elástico"]),t(["o look, gente, ficou"])-0.1,1150,62],
 ["SETAD|o look tá aqui no carrinho",t(["o look, gente, ficou"]),"END"]]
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
