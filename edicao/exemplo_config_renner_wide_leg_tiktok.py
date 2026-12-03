# Renner (03/12): calça wide leg mais vendida da Renner no TikTok Shop, vestida em casa (selfie no espelho, blusa vermelha).
# Vídeo de calça: textos na blusa (880), legenda 1080, sem zoom. Ela fala o CTA do carrinho no fim.
# Saiu um começo de palavra solto entre "calça jeans" e "fina".
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    try: i=find(seq,after)
    except SystemExit: return
    W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
troca(["1","%"],"1%"); troca(["1","%"],"1%",20.0); troca(["elastano"],"elastano,"); troca(["sabe"],"sabe,",14.0); troca(["jeans"],"jeans",28.0)
troca(["juntinha"],"juntinha,"); troca(["então"],"então"); troca(["mais"],"mais,",26.4)
d["words"]=W
WIDE=d["bounds"][-1]
d["dest"]=[["CALÇA MAIS VENDIDA DA RENNER\nno TikTok Shop",0,t(["inclusive"])-0.05,880,72],
 ["Lavagem média · voltaram tamanhos",t(["voltaram"])-0.2,t(["e","assim"])-0.1,880,66],
 ["Wide leg · 1% de elastano",t(["wide"])-0.2,t(["corpo"])+0.4,880,70],
 ["SETA|a wide leg tá no|CARRINHO LARANJA",t(["olha","gente"])-0.1,t(["eu","uso"])-0.1],
 ["Uso tamanho 36",t(["eu","uso"]),t(["tecido"])-0.1,880,70],
 ["Tecido premium · dura mais",t(["tecido"]),t(["não","é","uma"])-0.1,880,70],
 ["Jeans com gramatura",t(["fina"])-0.2,t(["vale","demais"])-0.1,880,70],
 ["SETA|o preço tá no|CARRINHO LARANJA",t(["vale","demais"]),t(["coloquei"])-0.1],
 ["SETA|clica aqui no|CARRINHO LARANJA",t(["coloquei"]),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:50].replace(chr(10),' / '))
print(" ".join(w[2] for w in W))
