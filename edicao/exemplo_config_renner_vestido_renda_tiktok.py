# Renner (06/12): vestido de renda sem alça com paetê molhado (provador, selfie no espelho) — TikTok Shop.
# Base = vídeo falado (IMG_2766); o take sem fala (IMG_2765, costas e fenda) entra por cima da fala "com fenda" (cut_broll.mov).
# Saiu "super casa" (palavra que não dá para entender). Peça branca: SOMBRA=1.6. Sem CTA falado: seta no meio e no fim.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["num"],"no"); troca(["pegada"],"pegada"); troca(["conforto","a","mais"],"conforto a mais"); troca(["colcha"],"coxa.")
troca(["com"],"com",16.5); troca(["todo","alongado"],"todo alongado,"); troca(["tá"],"tá",26.5); troca(["incrível"],"incrível!")
d["words"]=W
d["dest"]=[["VESTIDO RENNER DE RENDA\ncom paetê molhado",0,3.6,1150,72],
 ["Renda · paetê molhado",3.65,t(["exatamente"])+0.6,1150,70],
 ["Provei o M · ideal P",t(["não","tinha"]),t(["vocês"])+0.4,1150,70],
 ["Silicone no busto",t(["silicone"])-0.2,t(["gente"],12.5)+0.3,1150,70],
 ["Forro até a coxa",t(["forro"])-0.2,t(["e","aí"])-0.05,1150,70],
 ["Alongado · com fenda",t(["todo alongado"])-0.3,18.95,1150,70],
 ["SETA|esse vestido tá no|CARRINHO LARANJA",t(["olha","que"])-0.05,t(["a","cara"])-0.1],
 ["Réveillon · piscina · praia",t(["a","cara"]),t(["olha","essa"])-0.1,1150,70],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["olha","essa"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print(" ".join(w[2] for w in W))
