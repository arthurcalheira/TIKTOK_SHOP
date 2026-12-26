# 26/12: Havaianas + Farm Rio, unboxing SEM fala (o áudio é bastidor). Gancho dela: "Encontrei a havaiana perfeita".
# Texto grande no alto, fora do produto (pedido dela no vídeo da saída de praia). uso: python3 <este> cut_words.json t1 ... t8 (fim de cada take)
import json,sys
f=[0]+[float(x) for x in sys.argv[2:]]; T=f[8]
d={"words":[],"bounds":[0,T],"blocks":[0],"cuts":[0],"labels":[],"dest":[["ENCONTREI A HAVAIANA PERFEITA\nHavaianas + Farm Rio",0,round(f[2],2),320,56],["SETAD|a havaiana tá aqui no carrinho",f[6],"END"],
  [" ",f[4]+.2,f[5]-.1,1150,70],[" ",f[7]+.5,T-.4,1150,70]]}
json.dump(d,open(sys.argv[1],"w"),ensure_ascii=False); print(d["dest"])
