import sys, json, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
SRC, WJ, MODEL, OUT = sys.argv[1:5]
W,H,FPS,FREEZE=1080,1920,int(__import__('os').environ.get('FPS','30')),1.4
BLACK="/usr/share/fonts/opentype/inter/Inter-Black.otf"; XB="/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
d=json.load(open(WJ)); raw=d["words"]; B=d["bounds"]; TOT=B[-1]; BB=d.get("blocks",B); CUTS=d.get("cuts",[])

# ---- correções de texto ----
words=[]; i=0
while i<len(raw):
    a,b,t=raw[i]
    if t=="C" and i+1<len(raw) and raw[i+1][2].startswith("&A"): words.append([a,raw[i+1][1],"C"+raw[i+1][2]]); i+=2; continue
    if t=="lá" and i+2<len(raw) and raw[i+2][2]=="tecas": words.append([a,raw[i+2][1],"lastex"]); i+=3; continue
    if words and (t.startswith("-") or t=="%"): words[-1][2]+=t.lstrip("-") if t=="%" else t; words[-1][1]=b; i+=1; continue
    words.append([a,b,t]); i+=1
# trocas gerais e de expressões (por vídeo, via JSON)
REPALL=d.get("repall",{}); FRASES=d.get("frases",[])
_w2=[]; _i=0
while _i<len(words):
    hit=False
    for seq,novo in FRASES:
        if [x[2].strip(",.?!") for x in words[_i:_i+len(seq)]]==seq:
            pont=words[_i+len(seq)-1][2][-1] if words[_i+len(seq)-1][2][-1] in ",.?!" else ""
            _w2.append([words[_i][0],words[_i+len(seq)-1][1],novo+pont]); _i+=len(seq); hit=True; break
    if not hit:
        a_,b_,t_=words[_i]; core=t_.rstrip(",.?!"); tail=t_[len(core):]
        _w2.append([a_,b_,REPALL.get(core,core)+tail]); _i+=1
words=_w2
KEEP={"C&A","Réveillon","Natal","Renner","P","M","G","GG","PP","Farm","Shein","Riachuelo","TikTok","Shop"}
for k,x in enumerate(words):
    prev=words[k-1][2] if k else "."
    seg_start=any(x[0]>=bb-0.05 and (k==0 or words[k-1][0]<bb-0.05) for bb in BB)
    if x[2].strip(",.?!") not in KEEP and not x[2].startswith("R$") and not (prev[-1] in ".?!" or seg_start): x[2]=x[2][0].lower()+x[2][1:]
    if seg_start or prev[-1] in ".?!": x[2]=x[2][0].upper()+x[2][1:]
rep={("detalha",1):"detalhe",("lindo,",1):"lindo?",("segundo",1):"segundo?",("babadinho",1):"babadinho.",("demais",1):"demais!",("sabe",1):"sabe?",("acinturadinho",1):"acinturadinho.",("Super",1):"Super",("chiquetoso",1):"chiquetoso,"}
if "rep" in d: rep={(a,n):r for a,n,r in d["rep"]}
cnt={}
for x in words:
    cnt[x[2]]=cnt.get(x[2],0)+1; x[2]=rep.get((x[2],cnt[x[2]]),x[2])
for k in range(1,len(words)):
    if words[k-1][2][-1] in ".?!": words[k][2]=words[k][2][0].upper()+words[k][2][1:]
starts=set()
for k,x in enumerate(words):
    if any(x[0]>=bb-0.05 and (k==0 or words[k-1][0]<bb-0.05) for bb in BB[1:]): starts.add(k)
chunks=[]; cur=[]
for k,x in enumerate(words):
    cur.append(x)
    nxt=words[k+1][0] if k+1<len(words) else 1e9
    if len(cur)>=3 or x[2][-1] in ",.?!" or nxt-x[1]>0.6 or (k+1) in starts: chunks.append(cur); cur=[]
if cur: chunks.append(cur)
spans=[]
for k,c in enumerate(chunks):
    st=c[0][0]; en=chunks[k+1][0][0] if k+1<len(chunks) else TOT
    spans.append((st,min(en,c[-1][1]+0.5)))

END=TOT+FREEZE
DEST=[]; LABELS=[]  # sempre vem do JSON (dest/labels)
PINK=(214,51,108)
if "dest" in d:
    DEST=[(x[0],x[1],END if x[2]=="END" else x[2],*x[3:]) for x in d["dest"]]
    LABELS=[tuple(x) for x in d["labels"]]
cache={}
def caption_img(k,act):
    key=("c",k,act)
    if key in cache: return cache[key]
    f=ImageFont.truetype(BLACK,62); toks=[x[2] for x in chunks[k]]
    im=Image.new("RGBA",(W,200),(0,0,0,0)); dr=ImageDraw.Draw(im)
    sp=dr.textlength(" ",font=f); ws=[dr.textlength(t,font=f) for t in toks]
    x=(W-(sum(ws)+sp*(len(toks)-1)))/2
    for i,t in enumerate(toks):
        dr.text((x,60),t,font=f,fill=(255,224,64) if i==act else (255,255,255),stroke_width=7,stroke_fill=(0,0,0)); x+=ws[i]+sp
    cache[key]=np.array(im); return cache[key]
def card(txt,size=56,fill=PINK,pad=40):
    key=("d",txt,size)
    if key in cache: return cache[key]
    f=ImageFont.truetype(BLACK,size); lines=txt.split("\n"); tmp=ImageDraw.Draw(Image.new("RGBA",(1,1)))
    lw=[tmp.textlength(l,font=f) for l in lines]; lh=int(size*1.22); bw=int(max(lw))+2*pad; bh=lh*len(lines)+int(size*0.8)
    im=Image.new("RGBA",(bw,bh),(0,0,0,0)); dr=ImageDraw.Draw(im)
    dr.rounded_rectangle((0,0,bw-1,bh-1),radius=int(size*0.45),fill=fill+(238,))
    for i,l in enumerate(lines): dr.text(((bw-lw[i])/2,int(size*0.33)+i*lh),l,font=f,fill=(255,255,255))
    cache[key]=np.array(im); return cache[key]

import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if os.environ.get("ESTILO")=="D": from estilo_d import texto, cta, promo, etiqueta, selo, cta_selo
else:
    from estilo import texto, cta
    promo=None
from cor import corrigir_pele, cor_natural_limpo, cor_vivo
def caption_img(k, act=None):
    key=("c",k)
    if key in cache: return cache[key]
    cache[key]=texto([" ".join(x[2] for x in chunks[k])],"sans",58); return cache[key]
def label_img(txt):
    key=("l",txt)
    if key not in cache: cache[key]=etiqueta(txt) if os.environ.get("ESTILO")=="D" else texto([txt],"serif",48,align="left")
    return cache[key]
def serif_img(txt,size=92):
    key=("s",txt,size)
    if key in cache: return cache[key]
    cache[key]=texto(txt.split(chr(10)),"serif",size); return cache[key]
def comp(fr,rgba,x,y,alpha=1.0):
    h,w_=rgba.shape[:2]; x=int(x); y=int(y)
    x0,y0=max(x,0),max(y,0); x1,y1=min(x+w_,W),min(y+h,H)
    if x1<=x0 or y1<=y0: return
    s=rgba[y0-y:y1-y,x0-x:x1-x].astype(np.float32); a=s[...,3:4]/255*alpha
    fr[y0:y1,x0:x1]=(fr[y0:y1,x0:x1]*(1-a)+s[...,2::-1]*a).astype(np.uint8)

det=cv2.FaceDetectorYN.create(MODEL,"",(540,960),0.6)
LUT=(np.clip((np.arange(256)/255)**0.95*1.015,0,1)*255).astype(np.uint8)
if __import__('os').environ.get("COR")=="3": LUT=np.arange(256,dtype=np.uint8)   # cor 3 não clareia os meios-tons
face=None
from pele import suavizar_rosto, tirar_brilho
BRILHO_ROSTO=float(__import__('os').environ.get('BRILHO_ROSTO','0'))   # 12/11: tira oleosidade do rosto (0–1)
marcos=None
SUAVE=int(os.environ.get("SUAVE","10"))
def beauty(fr,n):
    global face, marcos
    if n%3==0:
        _,f=det.detect(cv2.resize(fr,(540,960)))
        face=None; marcos=None
        if f is not None:
            f=max(f,key=lambda r:r[2]*r[3])
            if f[2]*2>60: face=[int(v*2) for v in f[:4]]; marcos=[(f[4+2*i]*2,f[5+2*i]*2) for i in range(5)]
    out=cv2.LUT(fr,LUT)
    out=suavizar_rosto(out,face,SUAVE,marcos)
    return tirar_brilho(out,face,BRILHO_ROSTO,marcos) if BRILHO_ROSTO>0 else out

dec=subprocess.Popen(["ffmpeg","-v","error","-i",SRC,"-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",SRC,
  "-map","0:v","-map","1:a","-af",f"highpass=f=80,loudnorm=I=-14:TP=-1.5:LRA=11,apad","-t",f"{END:.3f}",
  "-c:v","libx264","-preset","fast","-crf",os.environ.get("CRF_MASTER","10"),"-pix_fmt","yuv420p","-c:a","aac","-profile:a","aac_low","-b:a","192k","-ar","44100","-ac","2",
  "-movflags","+faststart",OUT],stdin=subprocess.PIPE)
ZD=float(os.environ.get("ZOOM_DEST","0"))
ZRAMPA=float(os.environ.get("ZOOM_RAMPA","0.35"))   # 15/11: ela prefere o zoom indo e vindo lento -> 1.2
SEM_ZOOM=json.loads(os.environ.get("SEM_ZOOM","[]"))   # [[a,b],...]: sem zoom nenhum (quadro aberto, mostra a peça inteira)
JAN=None; JUNTA=float(os.environ.get("ZOOM_JUNTA","0")); ZBASE=float(os.environ.get("ZOOM_BASE","0.03"))   # ZOOM_BASE: vaivém de base por trecho (17/11: 0 = sem vaivém)
def zoom_destaque(t, rampa=None):
    rampa=rampa or ZRAMPA
    if ZD<=0: return 1.0
    global JAN
    if JAN is None:   # janelas de zoom; ZOOM_JUNTA (17/11): destaques com intervalo < JUNTA viram um zoom só (sem ir e voltar a cada texto)
        js=sorted([float(i[1]),float(i[2])] for i in DEST if i[0]!="HOOK" and "|" not in i[0] and i[2]!="END"); JAN=[]
        for a,b in js:
            if JAN and a-JAN[-1][1]<JUNTA: JAN[-1][1]=max(JAN[-1][1],b)
            else: JAN.append([a,b])
    best=0.0
    for s,e in JAN:
        if not (s<=t<e): continue
        k=min(1,(t-s)/rampa,(e-t)/rampa); k=k*k*(3-2*k); best=max(best,k)
    return 1+ZD*best
TOPO_LEG=int(os.environ.get("TOPO_SEGURO","270"))
def comp_leg(fr,im,ocup,y):
    # legenda nunca em cima de gancho/selo/CTA/destaque: se colidir, sobe para logo acima da faixa ocupada; sem espaço, desce; senão some
    r0,r1=_ext(im); y=max(int(y),TOPO_LEG-r0)
    def bate(yy): return any(not (yy+r1+12<a or yy+r0-12>b) for a,b in ocup)
    if bate(y):
        cands=[int(a-r1-24) for a,b in ocup]+[int(b-r0+24) for a,b in ocup]
        cands=[c for c in sorted(cands,key=lambda c:abs(c-y)) if TOPO_LEG<=c+r0 and c+r1<=1480 and not bate(c)]
        if not cands: return
        y=cands[0]
    comp(fr,im,0,y)
_EXT={}
def _ext(im):
    # linhas com conteúdo visível (alfa forte) da imagem RGBA: (topo, base) relativos
    k=(im.shape,int(im[...,-1].sum()))
    if k not in _EXT:
        a=im[...,3] if im.shape[2]==4 else np.full(im.shape[:2],255,np.uint8); r=np.where(a.max(axis=1)>90)[0]
        _EXT[k]=(int(r[0]),int(r[-1])) if len(r) else (0,0)
    return _EXT[k]
def overlay(fr,t):
    ocup=[]   # 25/11 (pedido dela: "gancho e legenda no mesmo local, não deixar acontecer mais"): faixas ocupadas por gancho/selo/CTA/destaques
    TOPO=int(os.environ.get("TOPO_SEGURO","270"))   # 26/11: no feed o cabeçalho (foto + nome + "Traduções") cobre até y≈260: nada acima disso
    lab=False
    for txt,s,e in LABELS:
        if s<=t<e:
            li=label_img(txt); ly=max(TOPO,int(os.environ.get("LABEL_Y","240"))); comp(fr,li,0,ly); lab=ly+_ext(li)[1]+22; ocup.append((ly+_ext(li)[0],ly+_ext(li)[1]))
    if lab: TOPO=max(TOPO,lab)   # 27/11 ("sobreposição dos nomes na parte de cima"): o resto começa abaixo da etiqueta MEDIDA (antes +60 fixo e encavalava)
    for item in DEST:
        if os.environ.get("SEM_CUPOM")=="1" and (item[0]=="HOOK" or item[0].startswith(("SELO|","CTASELO|"))): continue   # 20/11: versão base sem cupom (aplicar_cupom.py põe depois)
        txt,s,e=item[:3]; ypos=item[3] if len(item)>3 else 1250; fsz=item[4] if len(item)>4 else 92
        if s<=t<e:
            if txt=="HOOK":
                im=cache.get("HOOK")
                if im is None:
                    hk=cv2.imread(os.environ["HOOK_PNG"],cv2.IMREAD_UNCHANGED); im=cache["HOOK"]=cv2.cvtColor(hk,cv2.COLOR_BGRA2RGBA)
            elif txt.startswith("PROMO|") and promo:
                im=cache.get(txt)
                if im is None: im=cache[txt]=promo(txt[6:])
            elif txt.startswith("ADESIVO|"):
                # recorte da modelo (adesivo_modelo.py): ADESIVO|arquivo.png|x_esquerda ; y = centro. Entra deslizando e sai em fade.
                _,arq,xe=txt.split("|"); im=cache.get(txt)
                if im is None:
                    a_=cv2.imread(arq,cv2.IMREAD_UNCHANGED); im=cache[txt]=cv2.cvtColor(a_,cv2.COLOR_BGRA2RGBA)
                pin=min(1,(t-s)/0.35); pout=min(1,(e-t)/0.25); pin=pin*pin*(3-2*pin)
                comp(fr,im,int(xe)+int((1-pin)*120),ypos-im.shape[0]/2,min(pin,pout)); continue
            elif txt.startswith("SETAD|"):
                # 13/12: seta discreta — uma linha em itálico ("confere seu tamanho aqui") + seta menor
                import seta_carrinho as SC
                if txt not in cache:
                    ti,ty=SC.texto_discreto(txt.split("|",1)[1] or "confere seu tamanho aqui"); ar,(ax,ay)=SC.seta_discreta(); cache[txt]=(ti,ty,ar,ax,ay)
                ti,ty,ar,ax,ay=cache[txt]
                p=min(1,(t-s)/0.25,max(0,(e-t)/0.2)) if s>0 else 1.0
                comp(fr,ti,0,ty,p); comp(fr,ar,ax,ay+int(SC.balanco(t,s)*0.7),p)
                ocup.append((ty+_ext(ti)[0],ay+ar.shape[0]+20)); continue
            elif txt.startswith("SETA|"):
                # 28/11 (TikTok Shop): seta laranja balançando para o carrinho laranja (canto inferior esquerdo). SETA|linha itálico|LINHA CAIXA ALTA
                import seta_carrinho as SC
                if txt not in cache:
                    _,l1,l2=(txt.split("|")+["",""])[:3]; ti,ty=SC.texto(l1 or "clica aqui no",l2 or "CARRINHO LARANJA"); ar,(ax,ay)=SC.seta(); cache[txt]=(ti,ty,ar,ax,ay)
                ti,ty,ar,ax,ay=cache[txt]
                p=min(1,(t-s)/0.25,max(0,(e-t)/0.2)) if s>0 else 1.0
                comp(fr,ti,0,ty,p); comp(fr,ar,ax,ay+SC.balanco(t,s),p)
                ocup.append((ty+_ext(ti)[0],ay+ar.shape[0]+20)); continue
            elif txt.startswith("SELO|"):
                im=cache.get(txt)
                if im is None: _,g,l=(txt.split("|")+[""])[:3]; im=cache[txt]=selo(g,l,tam=int(os.environ.get("SELO_TAM","190")))   # 15/11: 140 = menor (ela achou o 30% OFF grande demais em cima da blusa)
            elif txt.startswith("CTASELO|"):
                im=cache.get(txt)
                if im is None: _,an,pa,de,g,l=txt.split("|"); im=cache[txt]=cta_selo(pa,an,de,g,l)
            elif txt.startswith("CTA|"):
                im=cache.get(txt)
                if im is None:
                    _,an,pa,de,ex=(txt.split("|")+[""])[:5]; im=cache[txt]=cta(pa,an,de,extra=ex or None)
            elif txt.startswith("Comenta QUERO"):
                im=cache.get("cta");
                if im is None: im=cache["cta"]=cta()
            else: im=serif_img(txt,fsz)
            p=1.0 if s==0 else min(1,(t-s)/0.25)
            r0,r1=_ext(im); y0=max(ypos-im.shape[0]/2,TOPO-r0)   # conteúdo nunca acima da área segura do topo
            comp(fr,im,0,y0,p); ocup.append((y0+r0,y0+r1))
    for k,(s,e) in enumerate(spans):
        if s<=t<e and t>=float(os.environ.get("CAP_FROM","0")) and t<float(os.environ.get("CAP_UNTIL","1e9")): comp_leg(fr,caption_img(k),ocup,int(os.environ.get("CAP_Y3","1080")) if any(a<=t<b for a,b in json.loads(os.environ.get("CAP_RANGES3","[]"))) else int(os.environ.get("CAP_Y2",os.environ.get("CAP_Y","1440"))) if (t>=float(os.environ.get("CAP_SWITCH","1e9")) or any(a<=t<b for a,b in json.loads(os.environ.get("CAP_RANGES","[]")))) else int(os.environ.get("CAP_Y","1440")))   # CAP_RANGES3/CAP_Y3 (17/11): 3ª altura, ex.: provador de calça (legenda na blusa)
n=0; fb=W*H*3; last=None; last_face=None
SO=json.loads(os.environ.get("SO_TRECHOS","[]")); PRETO=bytes(fb)   # SO_TRECHOS='[[a,b],...]': fora deles sai preto (para emendar no render anterior)
while True:
    buf=dec.stdout.read(fb)
    if len(buf)<fb: break
    fr=np.frombuffer(buf,np.uint8).reshape(H,W,3).copy(); t=n/FPS
    if SO and not any(a<=t<b for a,b in SO): enc.stdin.write(PRETO); n+=1; continue   # só re-renderiza os trechos pedidos
    fr=corrigir_pele(fr,-8.0,2.5,1.0 if os.environ.get("COR")=="3" else 1.06)   # cor 3: sem o contraste extra no quadro inteiro
    if os.environ.get("COR")=="2": fr=cor_natural_limpo(fr, float(os.environ.get("TEMP","0")))
    elif os.environ.get("COR")=="3": fr=cor_vivo(fr, float(os.environ.get("TEMP","3")), float(os.environ.get("VIB","0.22")))
    fr=beauty(fr,n)
    if CUTS:
        bnd=CUTS+[TOT]; si=max(i_ for i_,c in enumerate(CUTS) if c<=t+1e-6)
        c0,c1=bnd[si],bnd[si+1]; pr=min(1,max(0,(t-c0)/max(c1-c0,0.01)))
        pr=pr*pr*(3-2*pr)                       # suavizado
        z=1+ZBASE*pr if si%2==0 else 1+ZBASE-ZBASE*pr
        z*=zoom_destaque(t)                     # 11/11: zoom pequeno quando entra um destaque
        if any(a<=t<b for a,b in SEM_ZOOM): z=1.0
        cx,cy=W/2,H*0.38
        Mz=np.float32([[z,0,cx*(1-z)],[0,z,cy*(1-z)]])
        fr=cv2.warpAffine(fr,Mz,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REFLECT)
    _nk=float(os.environ.get("NITIDEZ","0.15" if os.environ.get("COR")=="3" else "0.25"))
    _bl=cv2.GaussianBlur(fr,(0,0),1.0); fr=cv2.addWeighted(fr,1+_nk,_bl,-_nk,0)   # nitidez leve de compensação
    last=fr.copy()
    if face is not None and face[3]>140 and face[1]>60: last_face=fr.copy()
    overlay(fr,t); enc.stdin.write(fr.tobytes()); n+=1
for j in range(int(FREEZE*FPS)):
    fr=(last_face if last_face is not None else last).copy(); overlay(fr,(n+j)/FPS); enc.stdin.write(fr.tobytes())
enc.stdin.close(); enc.wait(); print("frames",n)
