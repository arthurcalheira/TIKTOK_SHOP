# Renner (29/11): calça reta premium vestida (selfie no espelho) — TikTok Shop. Vídeo de calça: textos na blusa, sem zoom.
# Saiu o "como eu disse" (referência a outro vídeo). Seta no meio (depois da cintura alta) e no fim.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["99","%"],"99%"); troca(["1","%"],"1%"); troca(["gente"],"gente,",8.0); troca(["veste"],"veste"); troca(["muito","bem","atrás"],"muito bem atrás.")
troca(["bem","bem"],"bem"); troca(["num"],"no"); troca(["mais","a","trama"],"mais, a trama é"); troca(["fechada"],"fechada,")
troca(["dando"],"dando"); troca(["assim"],"assim,",35.0); troca(["que","abraça"],"que abraça"); troca(["áspero"],"áspero,"); troca(["duro"],"duro,")
troca(["de","só","vestir"],"só de vestir")
d["words"]=W
TOT=d["bounds"][-1]
d["dest"]=[["CALÇA RETA PREMIUM\no que ela tem de diferente?",0,t(["gente"])-0.05,880,74],
 ["99% algodão · 1% elastano",t(["gente"])+0.1,t(["que","dá"])+1.4,880,70],
 ["Modelagem reta",t(["modelagem"])-0.2,t(["perna"])+0.4,880,70],
 ["Cintura alta",t(["cintura"])-0.2,t(["e","assim"])-0.15,880,70],
 ["SETA|a reta tá no|CARRINHO LARANJA",t(["e","assim"])-0.1,t(["durar"])+0.6],
 ["Trama mais fechada",t(["mais, a trama é"])+0.2,t(["maior"])+0.3,880,70],
 ["Costuras reforçadas",t(["costuras"])-0.2,t(["reforços"])+0.6,880,70],
 ["Toque macio",t(["toque"])-0.2,t(["macia"])+0.5,880,70],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["gente"],39.0)-0.1,"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print("TOT",round(TOT,2)); print(" ".join(w[2] for w in W))
