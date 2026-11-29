# Renner (29/11): linha de jeans premium, "o que muda na prática" — TikTok Shop (link: calça reta).
# Parte 1 com as calças na mão (textos baixos, em cima das pernas da calça, longe do cós/detalhe que ela mostra);
# parte 2 vestida com a reta (pele de calça: textos na blusa, sem zoom). Seta no "Eu tô com a reta aqui" e no fim.
# 29/11 (pedido dela): saiu a parte que fala de todas as calças ("eu tô com a reta aqui, a wide leg e a barrel. Bora vestir?"): termina a calça na mão e vai direto para ela vestida. Seta 1 passou para o início da parte vestida.
# Saíram: tentativas repetidas ("O que...", 2ª "construção com mais fios", "trama bem fechadinha" x3) e "99% algodão" repetido na parte vestida.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["segunda","reina"],"Segundo a Renner,"); troca(["1","%"],"1%"); troca(["estou"],"tô"); troca(["wide","leg"],"wide leg,")
troca(["barrel"],"barrel."); troca(["para","dar"],"pra dar"); troca(["modelagem"],"modelagem."); troca(["aqui"],"aqui,",21.5)
troca(["a","gente","tá","incrível"],"Tá incrível."); troca(["a","gente","tá","muito","maravilhosa"],"Gente, tá muito maravilhosa.")
troca(["para","mim","é","o","número","1"],"Pra mim é a número 1."); troca(["reta","que"],"reta, que",25.9)
d["words"]=W
WEAR=B[6]; TOT=d["bounds"][-1]
d["dest"]=[["JEANS PREMIUM DA RENNER\no que muda na prática?",0,B[1]-0.05,930,74],
 ["Mais fios · mais encorpado",B[1],B[3]-0.1,1330,64],
 ["Trama fechada · dura mais",B[3],B[4]-0.1,1330,64],
 ["Acabamento reforçado",B[4],B[5]-0.1,1330,64],
 ["1% de elastano",t(["tem","1%"],B[5]),WEAR-0.1,1330,64],
 ["SETA|a reta tá no|CARRINHO LARANJA",WEAR+0.1,t(["imprescindível"],WEAR)+0.5],
 ["Reta · alonga as pernas",t(["mais","democrático"],WEAR)-0.2,t(["tá incrível"])+0.5,880,70],
 ["Toque macio",t(["toque"],WEAR)-0.2,t(["surreal"])+0.4,880,70],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["e","modelagem"],WEAR)-0.2,"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print("WEAR",round(WEAR,2),"TOT",round(TOT,2)); print(" ".join(w[2] for w in W))
