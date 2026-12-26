# 26/12: Renner, blusa de poá amarela (IMG_9266). No TikTok Shop só tem a blusa: tudo da calça cargo fica fora.
# "Renner acima": gancho no alto (y=95), com a imagem 100 px mais baixa nos primeiros 2,6 s para o texto ficar acima da cabeça. O rosto chega ao topo do quadro em vários trechos, então os destaques vão sobre a calça preta (y=1395) e a legenda em 1480.
import json,os,sys
exec(open(os.path.join(os.environ["EDICAO"],'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
Y=1395
a=[t(["e","eu","achei"]),t(["com","esse","amarelo"]),t(["com","a","bolinha"]),t(["a","manguinha"]),t(["o","busto"]),t(["tem","essa","estrutura"]),t(["mas","não"]),t(["que","dá"]),t(["elástico"]),t(["lastex"]),t(["o","look"])]
L=[["BLUSA DE POÁ DA RENNER\nprovei na loja e tinha que ser minha",0,a[0],95,70],["Amarelo manteiguinha",a[1],a[2],Y,66],["Bolinha preta",a[2],a[3],Y,70],["Manga longa com lacinho",a[3],a[4],Y,64],["Busto marcadinho",a[4],a[5],Y,70],
 ["Estrutura de corset",a[5],a[6],Y,68],["Sem estrutura fixa",a[6],a[7],Y,68],["Bem acinturada",a[7],a[8],Y,70],["Elástico na manguinha",a[8],a[9],Y,66],["Lastex atrás",a[9],a[10],Y,70]]
d["dest"]=[[x,i,round(f-0.1,3),y,s] for x,i,f,y,s in L]+[["SETAD|a blusa tá aqui no carrinho",a[10],"END"]]
print("CAP_FROM",a[0])
troca(["ser","mesmo"],"ser meu."); troca(["poá","e","eu","achei","falei"],"poá. E eu achei, falei:"); troca(["poá","quem","disse","eu"],"poá. Quem disse? Eu"); troca(["poá","com","esse"],"poá. Com esse"); troca(["gente","manteiguinha"],"gente, manteiguinha")
troca(["manguinha","a","gente"],"manguinha, gente,"); troca(["com","olha","a","maçã","dá","pra"],"com, olha, amarração pra"); troca(["marcadinho","tem"],"marcadinho. Tem"); troca(["viés","não","que"],"viés, né? Que")
troca(["atrás","o","look","que","a","gente","ficou","perfeito","eu"],"atrás. O look, gente, ficou perfeito. Eu") if False else None
i=find(["o","look"]); W[i][2]="O"; W[i+1][2]="look,"; j=find(["que","a","gente","ficou"]); W[j:j+4]=[[W[j][0],W[j+2][1],"gente,"],[W[j+3][0],W[j+3][1],"ficou"]]; k=find(["perfeito"]); W[k][2]="perfeito."; W[k+1][2]="Eu"; W[i-1][2]="atrás."
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
