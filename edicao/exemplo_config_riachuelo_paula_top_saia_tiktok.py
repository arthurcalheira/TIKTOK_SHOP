# 26/12: collab Riachuelo + Paula Furtado (IMG_5193), dois vídeos separados: saia listrada e top. uso: EDICAO=... python3 <este> cut_words.json saia|top
# Textos grandes acima da cabeça: o cut.mov desce 200 px na saia e 250 no top (render.sh estica a faixa do topo, que é só parede) e TOPO_SEGURO=230.
import json,os,sys
q=sys.argv[2]
exec(open(os.path.join(os.environ["EDICAO"],'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
FIM=d["bounds"][-1]; Y=250
if q=="saia":
    z,l,m,u=t(["ela","tem"]),t(["não","tem"]),t(["olha","que"]),t(["pelo","tamanho"])
    L=[["SAIA RIACHUELO + PAULA FURTADO\nno tricoline em listras, um luxo",0,z,Y,56],["Zíper na lateral",z,l,Y,70],["Sem lastex atrás",l,m,Y,70],["Modelagem incrível",m,u,Y,70],["Uso o tamanho 36",u,"END",Y,70]]
    S=[["SETAD|a saia tá aqui no carrinho",m,u-0.1],["SETAD|confere seu tamanho aqui",u,"END"]]
    troca(["tá","um"],"tá um"); i=find(["pelo","tamanho"]); W[i][2]="Eu uso o"; W[i-1][2]="incrível."; W[i+2][2]="36"; W.append([W[i+2][1],round(FIM-0.05,3),"dela."])
else:
    f,a,b,l=t(["duplo"]),t(["e","a","alça"]),t(["essa","alça"]),t(["e","ter"])
    L=[["TOP RIACHUELO + PAULA FURTADO\nfica um pouco de barriga de fora",0,f,Y,56],["Tecido duplo",f,a,Y,70],["Alça combina com a saia",a,b,Y,64],["Amarra atrás",b,l,Y,70],["Com lastex",l,"END",Y,70]]
    S=[["SETAD|o top tá aqui no carrinho",b,"END"]]
    troca(["fora"],"fora."); troca(["tecido"],"Tecido"); troca(["gente"],"gente."); troca(["e","a","alça","senhora"],"E a alça, olha,"); troca(["e","ter","um"],"e tem")
d["dest"]=[[x,i,"END" if f=="END" else round(f-0.1,3),y,s] for x,i,f,y,s in L]+S
print("CAP_FROM",L[0][2],"FIM",FIM)
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(x)
print(" ".join(w[2] for w in d["words"]))
