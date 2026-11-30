"""Põe a seta do carrinho laranja por cima de um vídeo JÁ editado (sem refazer cor/legenda), opcionalmente tirando
marca d'água com delogo. 30/11 (sandálias, vídeo baixado do Instagram).
Uso: seta_por_cima.py entrada saida FIM '[["SETA|linha|LINHA",ini,fim],...]' ['delogo=x=..:y=..:w=..:h=..:enable=...,...']
Saída 1080x1920, 30 fps, x264 crf 12 (master para o emendar_trechos.py)."""
import sys, json, subprocess, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seta_carrinho as SC
src, out, FIM, itens = sys.argv[1], sys.argv[2], float(sys.argv[3]), json.loads(sys.argv[4])
pre = (sys.argv[5] + ",") if len(sys.argv) > 5 and sys.argv[5] else ""
W, H, FPS = 1080, 1920, 30
def comp(fr, rgba, x, y, a=1.0):
    h, w = rgba.shape[:2]; x, y = int(x), int(y)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0: return
    s = rgba[y0-y:y1-y, x0-x:x1-x].astype(np.float32); al = s[..., 3:4] / 255 * a
    fr[y0:y1, x0:x1] = (fr[y0:y1, x0:x1] * (1 - al) + s[..., 2::-1] * al).astype(np.uint8)
cache = {}
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-t", f"{FIM}", "-i", src, "-vf", f"{pre}fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-t", f"{FIM}", "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "fast", "-crf", "12",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", out], stdin=subprocess.PIPE)
n = 0; fb = W * H * 3
while True:
    b = dec.stdout.read(fb)
    if len(b) < fb: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy(); t = n / FPS
    for txt, s, e in itens:
        e = 1e9 if e == "END" else e
        if s <= t < e:
            if txt not in cache:
                _, l1, l2 = (txt.split("|") + ["", ""])[:3]
                ti, ty = SC.texto(l1 or "clica aqui no", l2 or "CARRINHO LARANJA"); ar, (ax, ay) = SC.seta(); cache[txt] = (ti, ty, ar, ax, ay)
            ti, ty, ar, ax, ay = cache[txt]; p = min(1, (t - s) / 0.25, max(0, (e - t) / 0.2)) if s > 0 else 1.0
            comp(fr, ti, 0, ty, p); comp(fr, ar, ax, ay + SC.balanco(t, s), p)
    enc.stdin.write(fr.tobytes()); n += 1
enc.stdin.close(); enc.wait(); print("frames", n)
