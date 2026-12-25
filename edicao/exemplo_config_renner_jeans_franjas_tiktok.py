# 25/12: Renner, 2 vestidos (jeans recorte basque; branco crochetado com franjas), cada um com vídeo falado e vídeo SEM fala (ela põe música). Ganchos com a loja oficial da Renner.
# uso: python3 <este> cut_words.json jeans|franjas|jeans_mudo|franjas_mudo
# Whisper: "recorte básica" = recorte basque; "projetado" = crochetado; "lancex" = lastex.
import json,os,sys
q=sys.argv[2]; LOJA="\nna loja oficial da Renner no TikTok Shop"; C="SETAD|tá na loja oficial da Renner aqui"; T="SETAD|confere seu tamanho aqui"; Y=1150
if q.endswith("mudo"):
    TT,h,z,s={"jeans_mudo":(9.25,"VESTIDO JEANS PRA VIDA INTEIRA",[(0.6,1.7),(3.6,4.6),(6.5,7.7)],5.0),"franjas_mudo":(9.83,"VESTIDO PRO RÉVEILLON",[(0.9,1.95),(4.9,5.9),(6.4,7.5)],5.2)}[q]
    d={"words":[],"bounds":[0,TT],"blocks":[0],"cuts":[0],"labels":[],"dest":[[h+LOJA,0,2.8,950,72],[C,s,"END"]]+[[" ",a,b,1150,70] for a,b in z]}
    json.dump(d,open(sys.argv[1],"w"),ensure_ascii=False); print(d["dest"]); sys.exit()
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
def faixas(L): return [[x,a,(b if b=="END" else round(b-0.1,3)),Y,s] for x,a,b,s in L]
if q=="jeans":
    a=[t(["ele","tem"]),t(["e","mais","pra"]),t(["o","busto"]),t(["esse","aqui"]),t(["mas","eu","gostei"]),t(["mas","atrás"]),t(["ele","vai"]),t(["mas","o","m"]),t(["mas","atrás"],25),t(["gente","jeans"]),t(["olha","o","recorte"]),t(["maravilhoso"])]
    d["dest"]=faixas([["VESTIDO JEANS DA RENNER"+LOJA,0,a[0],72],["Recorte basque",a[0],a[1],70],["Volume a partir do quadril",a[1],a[2],66],["Busto confortável",a[2],a[3],70],
     ["Sem lastex · uso P",a[3],a[4],70],["Dá suporte no busto",a[4],a[5],70],["Certinho atrás",a[5],a[6],70],["Cede 1 cm no uso",a[6],a[7],70],
     ["P justinho · M folgado",a[7],a[8],70],["Atrás não estica",a[8],a[9],70],["Jeans é pra vida inteira",a[9],a[10],68],["Bem acinturado",a[10],a[11],70]])
    d["dest"]+=[[T,a[3],a[4]-.1],[T,a[7],a[8]-.1],[C,a[11],"END"]]
    print("CAP_RANGES",[[a[3],a[4]-.1],[a[7],a[8]-.1],[a[11],99]])
    troca(["básica"],"basque,"); troca(["né"],"né?"); troca(["que","fica"],"que fica"); troca(["aqui","e"],"aqui, e"); troca(["lancex"],"lastex"); troca(["mais","ainda","confortável","ainda"],"mais confortável ainda.")
else:
    a=[t(["na","parte"]),t(["aqui","em","cima"]),t(["inclusive"]),t(["eu","uso"]),t(["e","a","cara"])]
    d["dest"]=faixas([["VESTIDO COM FRANJAS DA RENNER"+LOJA,0,a[0],68],["Saia acetinada",a[0],a[1],70],["Crochetado com franjas",a[1],a[2],70],["Frente única",a[2],a[3],70],["Uso P",a[3],a[4],70],["Verão, férias e Réveillon",a[4],"END",66]])
    d["dest"]+=[[T,a[3],a[4]-.1],[C,a[4],"END"]]
    print("CAP_RANGES",[[a[3],99]])
    troca(["vestido"],"vestido."); troca(["na","parte"],"Na parte"); troca(["drapeado"],"drapeado."); troca(["aqui","em"],"Aqui em"); troca(["projetado"],"crochetado,"); troca(["olha"],"olha",8.5); troca(["perfeição"],"perfeição.",9.5); troca(["inclusive"],"Inclusive"); troca(["também","então","é"],"também tem"); troca(["única"],"única."); troca(["eu","uso"],"Eu uso"); troca(["férias","e"],"férias, de")
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
