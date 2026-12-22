# 22/12: collab Riachuelo × Paula Furtado, 3 vídeos separados (provador) — TikTok Shop, máxima direto.
# uso: python3 <este> cut_words.json conjunto|curtinho|floral
# Peças curtas: destaques em 1210 e legenda em 1350 (abaixo da barra na maior parte); com a seta, legenda em 1110. Estampa forte: SOMBRA=2.0.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
q=sys.argv[2]; Y=1210; C="SETAD|a collab tá aqui no carrinho"; T="SETAD|confere seu tamanho aqui"; H="\nda collab com Paula Furtado"
if q=="conjunto":
    D=[["CONJUNTO LISTRADO DA RIACHUELO"+H,0,t(["o","short"])-0.1,1150,68],
     ["Short com amarração",t(["o","short"]),t(["olha","como"])-0.1,Y,70],
     ["Veste lindo atrás",t(["olha","como"]),t(["e","a","blusa"])-0.1,Y,70],
     ["Blusa com tecido duplo",t(["e","a","blusa"]),t(["a","gente","tem"])-0.1,Y,70],
     ["Amarração com botão",t(["a","gente","tem"]),t(["fica","um"])-0.1,Y,70],
     ["Abertinha atrás",t(["fica","um"]),t(["olha","que","lindeza"])-0.1,Y,70],
     [C,t(["olha","que","lindeza"]),t(["tô","usando"])-0.1],
     ["P em cima e P embaixo",t(["tô","usando"]),"END",Y,70],[T,t(["tô","usando"]),"END"]]
    troca(["toda"],"toda"); troca(["conjuntinho"],"conjuntinho"); troca(["esse"],"esse",19.0); troca(["decantadinho"],"decotadinho")
    troca(["lindeza"],"lindeza"); troca(["aqui"],"aqui.",19.5); troca(["pé"],"P"); troca(["pé"],"P"); troca(["embaixo"],"embaixo.")
elif q=="curtinho":
    troca(["e","assim","ficou","pronto"],"")
    D=[["VESTIDO CURTINHO DA RIACHUELO"+H,0,t(["manga"])-0.1,1150,68],
     ["Manga morcego soltinha",t(["manga"]),t(["estampa"])-0.1,Y,70],
     ["Estampa localizada",t(["estampa"]),t(["tem","lassex"])-0.1,Y,70],
     ["Lastex na cintura",t(["tem","lassex"]),t(["eu","tô"])-0.1,Y,70],
     ["Uso P · fica curtinho",t(["eu","tô"]),t(["olha","como"])-0.1,Y,70],[T,t(["eu","tô"]),t(["olha","como"])-0.1],
     ["Valoriza a cintura",t(["olha","como"]),t(["vamos","curtinho"])-0.1,Y,70],
     ["A cara do verão",t(["vamos","curtinho"]),"END",Y,70],[C,t(["vamos","curtinho"]),"END"]]
    troca(["viscosa"],"viscose,"); troca(["amostra"],"à mostra"); troca(["lassex"],"lastex"); troca(["como","eu","fecho"],"como fecha")
    troca(["região"],"região,",14.0); troca(["porque"],"porque"); troca(["cintura","e","super"],"cintura super"); troca(["vamos","curtinho"],"Um curtinho,"); troca(["gente"],"gente,",17.5); troca(["a","cara"],"a cara")
else:
    D=[["VESTIDO FLORAL DA RIACHUELO"+H,0,t(["ele","dá"])-0.1,1150,68],
     ["Ajusta no corpo",t(["ele","dá"]),t(["caixa","do"])-0.1,Y,70],
     ["Busto marcadinho",t(["caixa","do"]),t(["tem","zíper"])-0.1,Y,70],
     ["Zíper lateral · lastex atrás",t(["tem","zíper"]),t(["tô","com","tamanho"])-0.1,Y,66],
     ["Uso P · veste muito bem",t(["tô","com","tamanho"]),"END",Y,68],
     [T,t(["tô","com","tamanho"]),t(["estou","vestindo"])-0.1],[C,t(["estou","vestindo"]),"END"]]
    troca(["pouco","de","anastanto"],"um pouco de elastano."); troca(["lassecas"],"lastex"); troca(["estou","vestindo"],"Vestindo")
d["words"]=W; d["dest"]=D; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
