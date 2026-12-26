# 26/12: Renner, saída de praia roxa transpassada com detalhe dourado. "Só a saída de praia. A introdução e depois a peça": biquíni, link e cupom ficam fora.
# Ela pediu (26/12) os textos grandes EM CIMA DA CABEÇA, não no meio da roupa: gancho y=365, destaques y=325. Legenda pequena em 985, acima do detalhe dourado.
import json,os,sys
exec(open(os.path.join(os.environ["EDICAO"],'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
Y=325
def faixas(L): return [[x,a,(b if b=="END" else round(b-0.1,3)),y,s] for x,a,b,y,s in L]
a=[t(["amigas","olha"]),t(["e","o","arremate"]),t(["ela","é"]),t(["eu","peguei"]) if any(w[2].lower().startswith("peguei") for w in W) else 0,t(["aquele"]),t(["um","detalhe"]),t(["e","olha","como"])]
d["dest"]=faixas([["SAÍDA DE PRAIA DA RENNER\ntranspassada com detalhe dourado",0,a[0],365,66],["Detalhe metalizado",a[0],a[1],Y,70],["Na poliamida",a[1],a[2],Y,70],["Modelo curtinho",a[2],a[3],Y,70],
  ["P · ficou mais justinha",a[3],a[4],Y,66],["Transpassado",a[4],a[5],Y,70],["Metalizado dourado",a[5],a[6],Y,70]])+[["SETAD|confere seu tamanho aqui",a[3],a[5]-.1],["SETAD|a saída tá aqui no carrinho",a[6],"END"]]
print("CAP_FROM",a[0])
def tenta(*x,**k):
    try: troca(*x,**k)
    except Exception as e: print("sem",x[0])
tenta(["mesmo","eu"],"mesmo. Eu"); tenta(["p","ficou"],"P, ficou"); tenta(["corpo","aquele"],"corpo. Aquele"); tenta(["transpassado","um"],"transpassado. Um"); tenta(["gente","tem"],"gente tem aqui."); tenta(["ficou","tudo"],"ficou tudo",after=a[6])
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
