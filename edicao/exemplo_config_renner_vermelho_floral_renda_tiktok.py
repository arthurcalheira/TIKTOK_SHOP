# 27/12: pasta "Renner mais vendido", três vídeos separados: vermelho (IMG_4887), floral (IMG_4906) e renda (IMG_4910).
# uso: EDICAO=... python3 <este> cut_words.json vermelho|floral|renda
# Textos grandes acima da cabeça (TOPO_SEGURO=210); quando ela chega perto e o rosto sobe, fica só a legenda. Legenda na barra da peça.
import json,os,sys
q=sys.argv[2]
exec(open(os.path.join(os.environ["EDICAO"],'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
Y=225
if q=="vermelho":
    L=[["VESTIDO MAIS VENDIDO DA RENNER\nna loja oficial, aqui no TikTok Shop",0,t(["com","preço"]),Y,54],["Preço surreal",t(["com","preço"]),t(["ele","tem"]),Y,70],
     ["Toque geladinho",t(["ele","tem"]),t(["tem","várias"]),Y,70],["Várias cores",t(["tem","várias"]),t(["esgota"]),Y,70],["Esgota super rápido",t(["esgota"]),t(["e","esse","vermelho"]),Y,68],
     ["Acabou de entrar no vermelho",t(["e","esse","vermelho"]),t(["olha","a","ombreira"]),Y,56],["Drapeado",17.95,t(["que","super"]),Y,70],["Disfarça a barriga",t(["que","super"]),20.25,Y,68],
     ["Veste super bem",t(["que","vê"]),t(["olha","a","modelagem"]),Y,70],["Olha a modelagem",t(["olha","a","modelagem"]),26.15,Y,70],
     ["M fica mais soltinho",t(["sempre","pega"]),30.6,Y,68],["Numeração normal, justinho",31.75,t(["porque","estica"]),Y,58],["Poliamida que estica",t(["porque","estica"]),t(["mas","eu"]),Y,66],["Voa do site",t(["porque","a","gente"]),"END",Y,70]]
    A=[["SETAD|confere seu tamanho aqui",t(["sempre","pega"]),t(["porque","estica"])-0.1],["SETAD|o vestido tá aqui no carrinho",t(["já","corre"]),"END"]]
    troca(["super","real"],"surreal."); i=find(["ele","tem"]); W[i][2]="Ele"; troca(["poliamida","tem"],"poliamida. Tem"); troca(["gente","esgota"],"gente, esgota"); troca(["rápido"],"rápido."); i=find(["e","esse","vermelho"]); W[i][2]="E"
    troca(["entrar"],"entrar."); troca(["gente","olha","a","ombreira"],"Gente, olha a ombreira"); troca(["tem","gola"],"tem. Gola"); troca(["desfaça","olha"],"disfarça. Olha"); troca(["barriga","eu"],"barriga. Eu")
    troca(["que","vê","assim"],"que vestem assim,"); troca(["bem","gente","olha"],"bem. Gente, olha"); troca(["modelagem","dessa"],"modelagem dessa",24.0); troca(["trás","inclusive"],"trás. Inclusive,"); troca(["porque","a","gente"],"porque, gente,")
if q=="floral":
    e,o,p2,m,k,b,a2,g,v=t(["maravilhosa"]),t(["olha","essa"]),t(["poderia"]),t(["ele","é"]),t(["com","caimento"]),t(["atrás"]),t(["e","amigas"]),t(["tu","bota"]),t(["você","tá"])
    L=[["VESTIDO ACETINADO DA RENNER\nprovei e trouxe pra mim",0,e,Y,58],["Gramatura maravilhosa",e,o,Y,66],["Maxi flor com pincelada",t(["maxi"]),t(["as","cores"]),Y,62],["Cores lindíssimas",t(["as","cores"]),t(["e","outra"]),Y,70],
     ["Tô com o P",p2,m,Y,70],["Soltinho na lateral",m,k,Y,70],["Caimento feminino",k,20.1,Y,70],["Soltinho atrás também",b,a2,Y,64],["Tamanquinho dourado + clutch",g,v,Y,56],["Chique demais",v,"END",Y,70]]
    A=[["SETAD|confere seu tamanho aqui",p2,m+1.4],["SETAD|o vestido tá aqui no carrinho",a2,"END"]]
    troca(["mim","gente","acetinado","maravilhosa"],"mim. Gente, acetinado! Maravilhosa"); troca(["acetinado","olha"],"acetinado. Olha",4.6); troca(["incrível","maxi"],"incrível! Maxi"); troca(["estampa","as"],"estampa. As",9.9); troca(["lindíssimas","e"],"lindíssimas. E")
    troca(["p","ele"],"P. Ele"); troca(["sabe","atrás"],"sabe? Atrás"); troca(["soltinho","e","amigas"],"soltinho. E, amigas,"); troca(["tamanho","quim","dourado"],"tamanquinho dourado,"); troca(["demais","tá"],"demais! Tá")
if q=="renda":
    c,f,ca,mo,tm,nr,el,qe,te,ai,eu,fi,bl,ol=t(["a","cor"]),t(["fora","que"]),t(["a","calça"]),t(["modelagem"]),t(["tô","com"]),t(["na","região"]),t(["e","ela"]),t(["que","é","mais"]),t(["tem","até"]),t(["aí","é"]),t(["eu","já"]),t(["fica","com"]),t(["e","a","blusa"]),t(["olha","gente"])
    L=[["CONJUNTO DE RENDA DA RENNER\nchique demais",0,c,Y,58],["Mostarda queimado",c,8.35,Y,66],["Renda muito bem feita",f,ca,Y,66],["Calça 100% forrada",ca,mo,Y,68],["Modelagem maior",mo,tm,Y,70],["Calça 36",tm,nr,Y,70],["Super bem no bumbum",nr,el,Y,66],
     ["Blusa alongada e assimétrica",qe,te,Y,56],["Franjinhas no acabamento",te,t(["só","que"]),Y,60],["Blusa sem forro",ai,eu,Y,70],["Dá pra usar com silicone",eu,fi,Y,60],["Mais transparência",fi,fi+1.35,Y,68],["Blusa P",bl,ol,Y,70],["Chique demais",ol,"END",Y,70]]
    A=[["SETAD|confere seu tamanho aqui",tm,nr-0.1],["SETAD|confere seu tamanho aqui",bl,ol-0.1],["SETAD|o conjunto tá aqui no carrinho",ol,"END"]]
    troca(["demais","porque"],"demais! Porque"); troca(["aí","olha","branco"],"aí, olha: branco,"); troca(["preto","a","cor"],"preto. A cor"); troca(["queimado","olha"],"queimado. Olha"); troca(["peça","fora"],"peça! Fora")
    troca(["feita","a","calça"],"feita. A calça"); i=find(["100"]); W[i:i+4]=[[W[i][0],W[i+1][1],"100%"],[W[i+2][0],W[i+2][1],"forrada."],[W[i+3][0],W[i+3][1],"Modelagem"]]; troca(["que","chique","tá","essa"],"que chique tá essa",30.0); troca(["acabamento"],"acabamento,")
    troca(["gente","olha","como"],"gente. Olha como"); troca(["bem","na","região"],"bem na região"); troca(["bem","e","ela"],"bem. E ela"); troca(["renda","só"],"renda. Só",24.0); troca(["peito","fica"],"peito. Fica")
d["dest"]=[[x,round(i,3),"END" if f=="END" else round(f-0.1,3),y,s] for x,i,f,y,s in L]+A
print("CAP_FROM",L[0][2],"FIM",d["bounds"][-1])
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(x)
print(" ".join(w[2] for w in d["words"]))
