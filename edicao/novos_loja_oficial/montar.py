# Corta, legenda e desce a imagem, tudo em TEMPO DO BRUTO (sem rodar o Whisper de novo no corte).
# uso: python3 montar.py NOME DIR transcricao.log     (DIR tem in/A.mov, A.wav, yunet.onnx; NOME é uma chave de pecas.py)
# Sai em DIR: cut0.mov (corte), cut.mov (imagem descida só onde há parede livre acima da cabeça), cut_words.json, params.txt
import sys,os,re,json,wave,subprocess as sp,numpy as np,cv2
nome,D,log=sys.argv[1:4]; sys.path.insert(0,os.environ.get("PECAS") or os.path.dirname(os.path.abspath(__file__)))   # PECAS=pasta de outro pecas.py
from pecas import P
p=P[nome]; SP=1.25; FPS=30
w=wave.open(f"{D}/A.wav"); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float); n=len(x)//160
e=20*np.log10(np.sqrt((x[:n*160].reshape(n,160)**2).mean(1))+1)
fl,vz=np.percentile(e,10),np.percentile(e,90); thr=fl+0.25*(vz-fl); keep=[]
for a,b in p["blocos"]:
    low=e[int(a*100):int(b*100)]<thr; cur=a; k=0
    while k<len(low):
        m=k
        while m<len(low) and low[m]: m+=1
        g0,g1=a+k/100,a+m/100
        if m-k>=25 and g0>a+.03 and g1<b-.03: keep.append((round(cur,2),round(g0+.05,2))); cur=g1-.05
        k=max(m,k+1)
    keep.append((round(cur,2),b))
ini=[]; t=0
for a,b in keep: ini.append(t); t+=b-a
TOT=t/SP
def c(r):   # tempo do bruto -> tempo do corte
    for (a,b),s in zip(keep,ini):
        if r<a: return round(s/SP,3)
        if r<=b: return round((s+r-a)/SP,3)
    return round(TOT,3)
if not os.path.exists(f"{D}/cut0.mov") or json.load(open(f"{D}/keep.json"))!=[list(k) for k in keep]:
    f="".join(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={b-a-.015:.3f}:d=0.015[a{i}];" for i,(a,b) in enumerate(keep))
    f+="".join(f"[v{i}][a{i}]" for i in range(len(keep)))+f"concat=n={len(keep)}:v=1:a=1[v][a];[v]setpts=PTS/{SP},fps={FPS},scale=1080:1920,setsar=1[vo];[a]aresample=48000,atempo={SP}[ao]"
    sp.run(["ffmpeg","-v","error","-y","-i",f"{D}/in/A.mov","-filter_complex",f,"-map","[vo]","-map","[ao]","-c:v","libx264","-crf","12","-preset","veryfast","-pix_fmt","yuv420p","-c:a","pcm_s16le","-ac","1",f"{D}/cut0.mov"],check=True)
    json.dump(keep,open(f"{D}/keep.json","w"))
# palavras
W=[]
for l in open(log).read().split(f"== {os.path.basename(D.rstrip('/'))} ")[1].split("\n== ")[0].splitlines()[1:]:
    m=re.match(r"([\d.]+)-([\d.]+) p[\d.]+ (.*)",l)
    if m: W+=[[float(s),q] for q,s in re.findall(r"(\S+)@([\d.]+)",m[3])]; W.append([float(m[2]),None])
sub=dict(p["sub"]); usados=set(); pal=[]
for i,(s,q) in enumerate(W):
    if q is None: continue
    if any(a<=s<b for a,b in p.get("fora",[])): continue
    if s in sub: q=sub[s]; usados.add(s)
    if not q: continue
    f=next((z for z,_ in W[i+1:] if z>s),s+.4); a,b=c(s),c(f)
    k=q.split(" ")
    for j,z in enumerate(k): pal.append([round(a+(b-a)*j/len(k),3),round(max(a+(b-a)*(j+1)/len(k),a+.05),3),z])
assert not set(sub)-usados,("sub sem palavra",set(sub)-usados)
# cabeça
cap=cv2.VideoCapture(f"{D}/cut0.mov"); det=cv2.FaceDetectorYN.create(f"{D}/yunet.onnx","",(360,640),.5); X=[];T=[];i=0
while cap.grab():
    if i%5==0:
        _,r=det.detect(cv2.resize(cap.retrieve()[1],(360,640)))
        if r is not None: z=max(r,key=lambda z:z[2]*z[3])*3; X.append(i); T.append(z[1]-.28*z[3])
    i+=1
N=i; top=np.interp(np.arange(N),X,T); low=np.array([top[max(0,j-4):j+5].min() for j in range(N)])
F=p.get("faixa",24); LIVRE=p.get("livre",34); DMAX=p.get("dmax",250); juntas=sorted({c(a) for a,_ in p["blocos"]}); alvo=np.full(N,np.nan); dest=[]
for q,a,b,tam in p["dest"]:
    A=c(a); B=N/FPS if b=="END" else c(b)-.1; prec=355 if "\n" in q else 298
    j=np.arange(int(A*FPS),min(N,int(B*FPS))); ok=low[j]>=np.where(low[j]>=prec,-999,LIVRE)
    melhor=(0,0); k=0
    while k<len(ok):
        m=k
        while m<len(ok) and ok[m]: m+=1
        if m-k>melhor[1]-melhor[0]: melhor=(k,m)
        k=max(m,k+1)
    k,m=melhor
    if (m-k)/FPS<.65: print("FORA (cabeça no topo):",q.replace("\n"," / "),round(A,2)); continue
    d=np.clip(prec-low[j[k:m]].min(),0,DMAX); alvo[j[k]:j[m-1]+1]=d
    if low[j[k:m]].min()+d<prec-25: print("APERTADO:",q.replace("\n"," / "),int(low[j[k:m]].min()+d))
    A2=A if k==0 else j[k]/FPS; fim="END" if (b=="END" and m==len(ok)) else round(j[m-1]/FPS,3) if m<len(ok) else round(B,3)
    dest.append([q,round(A2,3) if A2>.05 else 0,fim,200,tam])
# descida: segura entre textos quando o vão é curto e a cabeça está livre; 0 onde ela encosta no topo
k=0
while k<N:
    if np.isnan(alvo[k]):
        m=k
        while m<N and np.isnan(alvo[m]): m+=1
        a=alvo[k-1] if k else (alvo[m] if m<N else 0); b=alvo[m] if m<N else a
        alvo[k:m]=np.linspace(a,b,m-k) if low[k:m].min()>=LIVRE else 0
        k=m
    else: k+=1
alvo=np.where(low<LIVRE-6,0,alvo); g=np.exp(-.5*(np.arange(-14,15)/6)**2); g/=g.sum(); des=np.zeros(N); lim=[int(z*FPS) for z in juntas]+[N]
for a,b in zip(lim,lim[1:]):
    if b>a: z=np.pad(alvo[a:b],14,mode="edge"); des[a:b]=np.convolve(z,g,"valid")
for a,b in p.get("zera",[]):   # trecho em que o cabelo encosta no topo: sem descer, e volta suave em 0,4 s
    a,b=c(a),c(b); q=np.arange(N)/FPS; r=np.clip((q-b)/.4,0,1); r=r*r*(3-2*r); des=np.where(q<a,des,des*np.where(q<b,0,r))
ruim=[round(j/FPS,2) for j in range(N) if des[j]>12 and top[j]<LIVRE-16]
if ruim: print("CABELO PODE ESTICAR em",ruim[0],"-",ruim[-1],len(ruim))
i_=sp.Popen(["ffmpeg","-v","error","-i",f"{D}/cut0.mov","-f","rawvideo","-pix_fmt","yuv444p","-r","30","-"],stdout=sp.PIPE); w_,h=1080,1920
o=sp.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","yuv444p","-s","1080x1920","-r","30","-i","-","-i",f"{D}/cut0.mov","-map","0:v","-map","1:a","-c:v","libx264","-crf","12","-preset","veryfast","-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","copy",f"{D}/cut.mov"],stdin=sp.PIPE)
y=np.arange(h,dtype=np.float32); mapx=np.tile(np.arange(w_,dtype=np.float32),(h,1)); j=0
while True:
    r=i_.stdout.read(w_*h*3)
    if len(r)<w_*h*3: break
    d=des[min(j,N-1)]; j+=1
    if d>.3:
        q=np.frombuffer(r,np.uint8).reshape(3,h,w_); m=np.where(y<F+d,y*F/(F+d),y-d).astype(np.float32); my=np.repeat(m[:,None],w_,1)
        r=np.stack([cv2.remap(z,mapx,my,cv2.INTER_LINEAR) for z in q]).tobytes()
    o.stdin.write(r)
o.stdin.close(); o.wait()
for q,a,b in p["setas"]: dest.append(["SETAD|"+q,c(a),"END" if b=="END" else round(c(b)-.05,3)])
json.dump({"words":pal,"bounds":[z/SP for z in ini]+[TOT],"blocks":juntas,"cuts":[z/SP for z in ini],"keep":keep,"dest":dest,"labels":[],"rep":[],"repall":{},"frases":[]},open(f"{D}/cut_words.json","w"),ensure_ascii=False)
gan=next(z for z in dest if "\n" in z[0]); prox=min([z[0] for z in pal if z[0]>=gan[2]-.12] or [gan[2]])
open(f"{D}/params.txt","w").write(f"{prox} {TOT:.3f} {p.get('sombra',1.5)}\n")
print("DUR",round(TOT,2),"CAP_FROM",prox,"juntas",juntas); [print(z) for z in dest]; print(" ".join(z[2] for z in pal))
