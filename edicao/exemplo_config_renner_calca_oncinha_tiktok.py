# 25/12: calça de oncinha (balloon cropped) da Renner, provador falado no espelho (TikTok Shop, máxima direto).
# Whisper: "balu" = balloon; "abalada" = abaloada. Ela aproxima/afasta o celular: 3 alturas de texto, sempre na blusa.
import os; exec(open(os.path.join(os.environ["EDICAO"],'config_base.py')).read())   # EDICAO = pasta scripts/edicao do analise-conteudos
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
a=[t(["acabou"]),t(["gente","ela"]),t(["eu","tô"]),t(["olha","como"]),t(["gente","é"]),t(["e","veste"]),t(["perfeita"]),]
d["dest"]=[["CALÇA DE ONCINHA DA RENNER\nna loja oficial da Renner no TikTok Shop",0,a[0]-0.1,860,68],
 ["Esgotou super rápido",a[0],a[1]-0.1,780,70],["Balloon cropped",a[1],a[2]-0.1,520,70],["Tenho 1,64 m · não ficou curta",a[2],a[3]-0.1,520,60],
 ["Mais abaloada",a[3],a[4]-0.1,520,70],["Estampa de onça",a[4],a[5]-0.1,520,70],["Veste bem atrás",a[5],a[6]-0.1,520,70],["Uso 36 · certinha na cintura",a[6],"END",770,62],
 ["SETAD|confere seu tamanho aqui",a[2],a[3]-0.1],["SETAD|tá na loja oficial da Renner aqui",a[6],"END"]]
print("CAP_RANGES",[[0,a[1]-0.05],[round(a[6]-0.05,2),99]])
troca(["esgotou","assim"],"esgotou assim,"); troca(["acabou"],"acabou."); troca(["eu","postei"],"Eu postei"); troca(["rápido"],"rápido."); troca(["eu","postei"],"Eu postei",4.5)
troca(["eu","tô","1","64m"],"eu tenho 1,64m"); troca(["mim"],"mim."); troca(["ficou","com","tamanho","ok"],"Ficou com tamanho ok."); troca(["olha","como"],"Olha como"); troca(["abalada"],"abaloada.")
troca(["bonita"],"bonita,",16.0); troca(["perfeita","então"],"Perfeita! Então,"); troca(["já","sabe"],"já sabe,"); troca(["certinho"],"certinha"); troca(["na","cintura"],"na cintura,")
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
