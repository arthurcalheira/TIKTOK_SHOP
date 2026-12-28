# Desce a imagem só nos trechos com parede livre acima da cabeça (estica a faixa do topo), com rampa suave.
# uso: python3 desce.py wide|barrel|reta|rampa.json entrada.mov saida.mov   (rampa.json = [[tempo, px que desce],...])
import json,sys,subprocess as sp,numpy as np
q,a,b=sys.argv[1:]
F=24   # altura da faixa do topo que estica
K=json.load(open(q)) if q.endswith(".json") else {"wide":[(0,180),(11.2,180),(11.75,0),(19.35,0),(19.85,180),(20.9,180),(21.3,0),(24.1,0),(24.6,190),(26.44,190),(26.45,0)],
   "barrel":[(0,240),(8.0,240),(8.45,0),(9.8,0),(10.3,235),(24.3,235),(24.75,0),(27.41,0),(27.42,130)],
   "reta":[(0,90),(7.75,90),(8.2,0),(9.95,0),(10.4,220),(15.15,220),(15.55,0),(18.35,0),(18.8,185),(21.35,185),(21.75,0),(22.75,0),(23.15,190),(25.7,190),(26.1,0),(29.15,0),(29.6,205),(37.0,205),(37.4,0)]}[q]
def D(t):
    for (t0,d0),(t1,d1) in zip(K,K[1:]):
        if t0<=t<t1: x=(t-t0)/(t1-t0); return d0+(d1-d0)*x*x*(3-2*x)
    return K[-1][1]
w,h=1080,1920
i=sp.Popen(["ffmpeg","-v","error","-i",a,"-f","rawvideo","-pix_fmt","yuv444p","-r","30","-"],stdout=sp.PIPE)
o=sp.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","yuv444p","-s",f"{w}x{h}","-r","30","-i","-","-i",a,"-map","0:v","-map","1:a","-c:v","libx264","-crf","12","-preset","veryfast","-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","copy",b],stdin=sp.PIPE)
n=0; y=np.arange(h,dtype=np.float32)
while True:
    r=i.stdout.read(w*h*3)
    if len(r)<w*h*3: break
    d=D(n/30); n+=1
    if d>0.01:
        f=np.frombuffer(r,np.uint8).reshape(3,h,w).astype(np.float32)
        m=np.where(y<F+d,y*F/(F+d),y-d); k=np.floor(m).astype(int); x=(m-k)[None,:,None]
        r=(f[:,k]*(1-x)+f[:,np.minimum(k+1,h-1)]*x+0.5).astype(np.uint8).tobytes()
    o.stdin.write(r)
o.stdin.close(); print(q,n,"quadros",o.wait())
