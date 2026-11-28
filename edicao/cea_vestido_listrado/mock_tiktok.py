"""Desenha por cima de um quadro uma simulação aproximada da interface do TikTok (só para conferir a posição da seta)."""
import sys
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGBA"); W, H = im.size
ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 34)
fb = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 38)
# link do produto (âncora) acima do @
d.rounded_rectangle((30, 1500, 600, 1568), radius=10, fill=(0, 0, 0, 110))
d.rounded_rectangle((44, 1512, 88, 1556), radius=8, fill=(255, 122, 26, 255))
d.text((104, 1514), "Vestido listrado C&A ...", font=f, fill=(255, 255, 255, 255))
d.text((34, 1590), "@fran.calheira", font=fb, fill=(255, 255, 255, 255))
d.text((34, 1645), "legenda do vídeo #tiktokshop ...", font=f, fill=(255, 255, 255, 230))
# coluna de botões
for k, y in enumerate([900, 1050, 1190, 1330, 1460]):
    d.ellipse((960, y, 1040, y + 80), fill=(255, 255, 255, 170))
# barra inferior
d.rectangle((0, 1790, W, H), fill=(0, 0, 0, 200))
d.text((W // 2 - 140, 30 + 130), "Seguindo   Para você", font=fb, fill=(255, 255, 255, 230))
Image.alpha_composite(im, ov).convert("RGB").save(out, quality=88)
