# 07/12: vestido listrado azul (viscose com elastano, um ombro com amarração) — TikTok Shop, máxima direto.
# Pedido dela: introdução = ela entrando e jogando a sacola (IMG_3361, sem cortar o silêncio: NOCUT) + "Olha tudo que eu trouxe de São Paulo";
# do vestido (IMG_3381) vale a 2ª tentativa da fala (a 1ª, "as estampas de...", ela gravou errado). Só esse vestido.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["estava"],"tava"); troca(["na","sarja"],"uma sarja,"); troca(["na","viscose"],"uma viscose"); troca(["para","usar"],"pra usar"); troca(["estar"],"tá")
d["words"]=W
d["dest"]=[["VESTIDO LISTRADO AZUL\nviscose com elastano",0,t(["uma","das"])-0.05,1150,72],
 ["Viscose com elastano",t(["mas","ele"]),t(["então","dá"])-0.1,1150,70],
 ["Ajuste no corpo",t(["então","dá"]),t(["ele","não"])-0.1,1150,70],
 ["Amarração · alça com ajuste",t(["ele","não"]),t(["tecido","duplo"])-0.1,1150,66],
 ["Tecido duplo no busto",t(["tecido","duplo"]),t(["então","ele"])-0.1,1150,70],
 ["Pala acinturada",t(["então","ele"]),t(["amigas"],26.0)-0.1,1150,70],
 ["Segura a barriguinha",t(["amigas"],26.0),t(["e","olha","atrás"])-0.1,1150,70],
 ["SETA|esse vestido tá no|CARRINHO LARANJA",t(["e","olha","atrás"]),t(["drapeado"])-0.1],
 ["Saia drapeada e fluida",t(["drapeado"]),t(["e","ele","combina"])-0.1,1150,70],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["e","ele","combina"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" ")
    if len(_ps)==1: _W2.append([_a,_b,_t]); continue
    _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:45].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
