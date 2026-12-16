# Renner (16/12): macacão de sarja branco, selfie no espelho em casa, COM FALA no formato TikTok Shop (IMG_3751, Drive 1SlaMY10XH9xhJBg-p-l36e99KhbAZtg7).
# Pedido dela: carrinho discreto (SETAD) como nos últimos; gancho com RENNER maior e "loja oficial no TikTok Shop" pequeno
# (MARCA_TAM=160 APOIO_TAM=32). Sem "Comenta QUERO" e sem % na tela. Layout de calça/macacão: SEM_ZOOM, destaques 860, legenda 1000.
import os; D0=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(D0,'config_base.py')).read()); exec(open(os.path.join(D0,'tiktok_fala_base.py')).read())
for s,n in [(["voou.","do","site","ele"],"voou do site. Ele"),(["busto","olha","não","marca"],"busto, olha, não marca."),(["muito","boa","tem"],"muito boa. Tem"),
 (["alça","olha","amarração"],"alça, olha, amarração"),(["de","trás","com"],"de trás, com"),(["lacex"],"Lastex"),(["estica.","tanto","assim."],"estica tanto assim."),
 (["peste"],"Veste"),(["uma","sarja","bem"],"Uma sarja bem"),(["pra...","vida"],"pra vida")]: troca(s,n)
d["words"]=W
TOT=d["bounds"][-1]; END=W[-1][1]
H=tt(["ele","tem"])-0.1
SETA=tt(["isso","aqui","é"],0,END-1.2)-0.1
Y,T=860,64
def D(txt,a,b): return [txt,a,b,Y,T]
dest=[["HOOK",0,H,int(os.environ.get("HOOK_Y","1150"))],
 D("Tecido duplo no busto",tt(["tecido","duplo"])-0.2,tt(["uma","sarja"])-0.1),
 D("Sarja firme · ótima gramatura",tt(["uma","sarja"]),tt(["tem","ajuste"])-0.1),
 D("Alça com ajuste",tt(["tem","ajuste"]),tt(["amarração"])-0.1),
 D("Amarração atrás · pele à mostra",tt(["amarração"]),tt(["e","outro"])+0.1),
 D("Lastex atrás",tt(["lastex"])-0.2,tt(["eu","tô"])-0.1),
 D("Usei P · 100 cm de quadril",tt(["eu","tô"]),tt(["mas","quem"])),
 D("Muito quadril? Atenção",tt(["mas","quem"])+0.1,tt(["lastex"],25)-0.1),
 D("Valoriza o bumbum",tt(["veste"])-0.2,tt(["comprimento"])-0.1),
 D("Perna comprida",tt(["comprimento"]),SETA-0.1),
 ["SETAD|confere seu tamanho aqui",SETA,"END"]]
fim=H
for x in dest[1:]:
    if "|" in x[0]: continue
    x[1]=max(x[1],fim+0.05); x[2]=min(x[2],x[1]+4.5,SETA-0.1); fim=x[2]
d["dest"]=dest; d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in dest: print(round(x[1],2), x[2] if x[2]=="END" else round(x[2],2), x[0][:60])
print("CAP_FROM=%.2f END=%.2f TOT=%.2f"%(H,END,TOT)); print("CAP_RANGES="+json.dumps([[round(SETA,2),99]]))
print(" ".join(w[2] for w in W))
