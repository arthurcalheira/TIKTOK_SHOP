# 27/12: pasta "Calça Renner premium", três vídeos separados: wide leg (IMG_0897), barrel (IMG_0901) e reta (IMG_0894, mesma gravação de 29/11, refeita no formato novo).
# uso: EDICAO=... python3 <este> cut_words.json wide|barrel|reta
# Textos grandes acima da cabeça (desce.py desce a imagem onde há parede livre); nos trechos bem de perto fica só a legenda, sem texto grande na roupa.
import json,os,sys
q=sys.argv[2]
exec(open(os.path.join(os.environ["EDICAO"],'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
Y=200
if q=="wide":
    e,to,tr,du,ac,wl,am,tm,ol,ci,mo,la,pe,fi=t(["ela","tem"]),t(["dando"]),t(["a","trama"]),t(["pra","dar"]),t(["o","acabamento"]),t(["essa","aqui"]),t(["um","pouquinho"]),t(["essa","aqui"],20),t(["olha","como"]),t(["a","cintura"]),t(["tá","com","modelagem"]),t(["a","lavagem"]),t(["olha","que"]),t(["tá","incrível"])
    L=[["WIDE LEG PREMIUM DA RENNER\no conforto, o toque dela",0,e,Y,58],["1% de elastano",e,to,Y,70],["Toque confortável",to,tr,Y,70],["Trama toda juntinha",tr,du,Y,66],["Mais durabilidade",du,11.25,Y,70],["Um pouco mais ampla que a reta",19.8,21.0,Y,54],["Cintura no corpo",24.65,mo,Y,68]]
    A=[["SETAD|confere seu tamanho aqui",tm,ci-0.1],["SETAD|a calça tá aqui no carrinho",la,"END"]]
    troca(["amigos"],"amigas,"); i=find(["1"]); W[i:i+2]=[[W[i][0],W[i+1][1],"1%"]]; troca(["premium","olha"],"premium. Olha,"); troca(["dela","ela"],"dela. Ela"); troca(["usar","mais"],"usar mais,"); troca(["reforço","na"],"reforço na")
    troca(["costura"],"costura."); troca(["amplitude","assim","de","perna"],"amplitude, assim, de perna,"); troca(["corpo","isso"],"corpo! Isso",29); troca(["aqui","tá","incrível"],"aqui tá incrível!",30)
elif q=="reta":
    n9,um,ar,mb,ol,mo,ci,fo,tr,du,co,se,to,su,na,go=t(["99"]),t(["1"]),t(["que","dá"]),t(["muito","bem"]),t(["olha","como"]),t(["ela","tem","modelagem"]),t(["cintura"]),t(["ela","foi"]),t(["a","trama"]),t(["dando"]),t(["as","costuras"]),t(["a","sensação"]),t(["um","toque"]),t(["super","macia"]),t(["não","é","aquele"]),t(["gente","que","coisa"])
    L=[["RETA PREMIUM DA RENNER\nolha como fica lindo o bumbum",0,3.25,Y,60],["99% algodão",3.3,um,Y,70],["1% de elastano",um,ar+0.35,Y,70],["Aquele ajuste no corpo",ar+0.4,7.95,Y,62],
     ["Modelagem reta",mo,12.95,Y,70],["Bem retinha na perna",13.05,14.95,Y,66],["Pensada pra durar mais",fo,21.4,Y,62],["Mais durabilidade",23.15,co,Y,70],["Costuras com reforço",co,25.85,Y,66],
     ["Sensação ao vestir",se,to-0.1,Y,68],["Toque que abraça",to,su-0.05,Y,70],["Super macia",su,na,Y,70],["Não é jeans áspero",na,37.05,Y,68]]
    A=[["SETAD|confere seu tamanho aqui",ci,fo-0.1],["SETAD|a calça tá aqui no carrinho",go,"END"]]
    for a_ in ("99","1"): i=find([a_]); W[i:i+2]=[[W[i][0],W[i+1][1],a_+"%"]]
    troca(["ajuste","gente","muito"],"ajuste, gente, veste muito"); troca(["atrás","olha"],"atrás. Olha"); troca(["bumbum","ela"],"bumbum! Ela"); troca(["reta","bem","bem","retinho"],"reta, bem retinho"); troca(["não","comprimento"],"no comprimento")
    troca(["perna","a"],"perna. A"); troca(["lindíssima","cintura"],"lindíssima, gente, cintura"); troca(["alta","e","assim"],"alta. E assim"); troca(["a","trama","muito","mais","fechada","dando"],"a trama é muito mais fechada, dando"); troca(["feita","e","o"],"feita. E o",28)
    troca(["assim","que","abraça"],"assim, que abraça"); troca(["áspero","duro","grosseiro"],"áspero, duro, grosseiro."); troca(["vontade","de","só"],"vontade só de")
else:
    n9,um,ar,mu,na,co,tq,ar2,se,cu,ca,sb,pc,al,be,me=t(["99"]),t(["1"]),t(["para","dar"]),t(["você","vê"]),t(["que","não","achata"]),t(["a","cor"]),t(["o","toque"]),t(["essa","daqui"]),t(["ela","é","mais"]),t(["mais","curtinha"]),t(["esse","cavalo"]),t(["sobrou"]),t(["é","um","comprimento"]),t(["1"],25),t(["ela","é","bem"]),t(["mas","me"])
    L=[["BARREL PREMIUM DA RENNER\nque não achata o bumbum",0,n9,Y,60],["99% algodão",n9,um,Y,70],["1% de elastano",um,ar,Y,70],["Arremate na modelagem",ar,8.15,Y,62],["Mais ampla",mu+0.25,na,Y,70],["Não achata o bumbum",na,co,Y,66],["Cor bonita",co,tq,Y,70],["Toque bonito no corpo",tq,ar2,Y,64],
     ["Não é armada",ar2,se,Y,70],["Mais sequinha",se,cu,Y,70],["Mais curtinha",cu,t(["esse","gancho"]),Y,70],["Cavalo mais alongado",ca,sb,Y,66],["Pegada cropped",pc,al+0.1,Y,70],["Tenho 1,64m",al+0.1,be,Y,70],["Gosta, sim ou não?",me,"END",Y,66]]
    A=[["SETAD|confere seu tamanho aqui",pc,be-0.1],["SETAD|a calça tá aqui no carrinho",be,"END"]]
    for a_ in (0,4): i=find(["99"] if a_==0 else ["1"]); W[i:i+2]=[[W[i][0],W[i+1][1],W[i][2]+"%"]]
    troca(["ideia"],"ideia."); troca(["apenas","de","elastano","para"],"apenas de elastano, pra"); troca(["e","vestir"],"e vestir"); troca(["bumbum","maravilhosa","a"],"bumbum, maravilhosa! A"); troca(["bonita","o"],"bonita, o"); troca(["sequinha","mais"],"sequinha, mais"); troca(["também","esse"],"também. Esse"); troca(["alongado"],"alongado,"); troca(["sobrou"],"sobrou")
    i=find(["cropped"]); W[i+1:i+3]=[[W[i+1][0],W[i+2][1],"sabe? Eu tenho 1,64m."]]; troca(["de","fato"],"De fato,")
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
