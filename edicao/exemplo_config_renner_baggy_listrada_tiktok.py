# 25/12: calça baggy listrada rosa goiaba da Renner (TikTok Shop, máxima direto). Introdução da sacola sem a calça branca + só o provador da listrada.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config_base.py')).read())
def troca(seq,novo,after=0.0):
    i=find(seq,after); W[i:i+len(seq)]=[[W[i][0],W[i+len(seq)-1][1],novo]] if novo else []
Y=850
a=[t(["bora"]),t(["primeiro"]),t(["quem","ainda"]),t(["gente"]),t(["a","cor"]),t(["foge"]),t(["olha","esse"])]
d["dest"]=[["CALÇA LISTRADA DA RENNER\nna loja oficial da Renner no TikTok Shop",0,a[0]-0.05,1400,70],
 ["Baggy mais sequinha",a[1],a[2]-0.1,Y,70],["Sem tanto volume",a[2],a[3]-0.1,Y,70],["Listrada pro verão",a[3],a[4]-0.1,Y,70],
 ["Rosa goiaba",a[4],a[5]-0.1,Y,70],["Foge do que você já tem",a[5],a[6]-0.1,Y,66],["Veste bem atrás",a[6],t(["olha","como"])-0.1,Y,70],
 ["SETAD|confere seu tamanho aqui",a[2],a[3]-0.1],["SETAD|tá na loja oficial da Renner aqui",a[6],"END"]]
troca(["diferente"],"diferentes."); troca(["listrado"],"listrada."); troca(["foge","tudo"],"foge de tudo"); troca(["casa","e"],"casa. E"); troca(["lindíssimo"],"lindíssima.")
d["words"]=W; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
_W2=[]
for _a,_b,_t in d["words"]:
    _ps=_t.split(" "); _du=(_b-_a)/len(_ps)
    for _k,_p in enumerate(_ps): _W2.append([round(_a+_k*_du,3),round(_a+(_k+1)*_du,3),_p])
d["words"]=_W2
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0].replace(chr(10),' / '))
print(" ".join(w[2] for w in d["words"]))
