# 26/12: Farm, 2 vestidos (azul Pão de Açúcar; marrom de tule com coqueiros), cada um com vídeo falado e vídeo SEM fala. 4 arquivos separados.
# uso: EDICAO=<scripts/edicao> python3 <este> cut_words.json azul|marrom|azul_mudo|marrom_mudo|tqc|tqc_mudo (tqc = tomara que caia). Ela não falou em "loja oficial": seta "o vestido tá aqui no carrinho".
import json,os,sys
q=sys.argv[2]; C="SETAD|o vestido tá aqui no carrinho"; T="SETAD|confere seu tamanho aqui"; Y=1150
if q.endswith("mudo"):
    TT,h,z,s={"azul_mudo":(7.6,"VESTIDO DA FARM\ncom a estampa do Rio de Janeiro",[(0.8,1.9),(3.3,4.4),(5.2,6.4)],4.0),"marrom_mudo":(6.533,"VESTIDO DA FARM\nfrente única com estampa de coqueiro",[(0.7,1.8),(3.3,4.3),(5.0,6.1)],3.3),"tqc_mudo":(5.667,"TOMARA QUE CAIA DA FARM\nlongo com fenda atrás",[(0.7,1.8),(2.4,3.3),(4.2,5.3)],2.9)}[q]
    d={"words":[],"bounds":[0,TT],"blocks":[0],"cuts":[0],"labels":[],"dest":[[h,0,2.6,950,66 if q=="tqc_mudo" else 78],[C,s,"END"]]+[[" ",a,b,1150,70] for a,b in z]}
    json.dump(d,open(sys.argv[1],"w"),ensure_ascii=False); print(d["dest"]); sys.exit()
exec(open(os.path.join(os.environ["EDICAO"],'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
def faixas(L): return [[x,a,(b if b=="END" else round(b-0.1,3)),Y,s] for x,a,b,s in L]
if q=="azul":
    a=[t(["olha","elastano"]),t(["todo"]),t(["olha","como"]),t(["ele","tá"]),t(["atrás"]),t(["então"]),t(["tamanho"])]
    d["dest"]=faixas([["VESTIDO LONGO DA FARM\nacinturado, com as costas de fora",0,a[0],72],["Elastano e poliamida",a[0],a[1],70],["Todo forrado",a[1],a[2],70],["Bem acinturado",a[2],a[3],70],
      ["Modelo mais longo",a[3],a[4],70],["Costas decotadas",a[4],a[5],70],["Modelagem um pouco menor",a[5],"END",64]])+[[T,a[5],a[6]-.1],[C,a[6],"END"]]
    print("CAP_FROM",a[0],"CAP_RANGES",[[a[5],99]])
    troca(["meninas"],"meninas,"); troca(["certinha"],"certinha."); troca(["é","um","vestido"],"É um vestido"); troca(["composição","e"],"composição e"); troca(["poliamida"],"poliamida,"); troca(["todo"],"todo"); troca(["forrado"],"forrado."); troca(["essa","parte"],"Essa parte")
    troca(["olha","assim"],"olha, assim,"); troca(["sem","sobra"],"sem sobra."); troca(["longo"],"longo."); troca(["cintura"],"cintura.",25)
elif q=="tqc":
    a=[t(["olha","gente"]),t(["tecido"]),t(["lastex"]),t(["só","que"]),t(["mas","olha"]),t(["com","fenda"]),t(["um","tamanho"])]
    d["dest"]=faixas([["TOMARA QUE CAIA DA FARM\npra você comprar o tamanho certo",0,a[0],66],["Viscose acetinada",a[0],a[1],70],["Tecido duplo na frente",a[1],a[2],68],["Lastex com silicone",a[2],a[3],70],
      ["O P não fechou em mim",a[3],a[4],68],["Mais justinho",a[4],a[5],70],["Fenda atrás",a[5],a[6],70],["Em mim, tamanho M",a[6],"END",70]])+[[T,a[3],a[5]-.1],[C,a[6],"END"]]
    print("CAP_FROM",a[0],"CAP_RANGES",[[a[3],99]])
    troca(["olha","gente"],"olha, gente,"); troca(["então","lastex"],"então, lastex,"); troca(["região"],"região,"); troca(["atrás","vou"],"atrás. Vou"); troca(["mostrar","essa"],"mostrar essa")
    troca(["justinho","com"],"justinho, com"); troca(["atrás","então"],"atrás. Então"); troca(["corpo"],"corpo.")
else:
    a=[t(["nada"]),t(["frente","única"]),t(["e","as","costas"]),t(["o","tule","estica"]),t(["esse","aqui"]),t(["pra","não"])]
    d["dest"]=faixas([["VESTIDO DE TULE DA FARM\nfrente única e todo forrado",0,a[0],70],["Forrado, nada de marcar",a[0],a[1],66],["Frente única",a[1],a[2],70],["Costas decotadas",a[2],a[3],70],
      ["Tule que estica mais",a[3],a[4],70],["Esse é o P · em mim, PP",a[4],"END",68]])+[[T,a[4],a[5]-.1],[C,a[5],"END"]]
    print("CAP_FROM",a[0],"CAP_RANGES",[[a[4],99]])
    troca(["marcar"],"marcar."); troca(["ele","é"],"Ele é"); troca(["decotadão"],"decotadão."); troca(["o","tule","estica"],"O tule estica"); troca(["elasticidade"],"elasticidade."); troca(["esse","aqui"],"Esse aqui")
    troca(["pp"],"PP."); troca(["eu","acho"],"Eu acho")
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
