"""Seta para o carrinho laranja do TikTok Shop (28/11, pedido da Fran: "precisa ter uma seta, algo que mostre
o local do carrinho laranja para as pessoas clicarem").

No TikTok, o link do produto (ícone laranja de sacola + nome do produto) fica no canto inferior esquerdo,
logo acima do @ do perfil: em 1080x1920, por volta de x 30-600 e y 1490-1570 (varia um pouco com o celular).
A seta aponta para baixo, à esquerda, até logo acima desse link, e balança devagar para chamar o olho.

Texto no estilo D (branco, Montserrat + Cormorant itálico, sombra suave). A seta é laranja, da cor do carrinho,
para a pessoa ligar uma coisa à outra.

No renderizador: ["SETA|linha em itálico|LINHA EM CAIXA ALTA", ini, fim]   (posição fixa, y não é usado)
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from estilo_d import SANS, SERIF_I, _sombra

W = 1080
LARANJA = (255, 122, 26)       # próximo do laranja do carrinho do TikTok Shop
PONTA_Y = int(os.environ.get("SETA_PONTA_Y", "1478"))   # onde a ponta da seta para (logo acima do link do produto)
SETA_X = int(os.environ.get("SETA_X", "175"))           # centro da seta (em cima do ícone do carrinho / início do link)
X_TXT = 84                                                # mesma margem da etiqueta


def _cart(d, x, y, s, cor):
    """ícone simples de carrinho (s = largura)."""
    lw = max(4, s // 9)
    d.line([(x, y), (x + s * 0.18, y), (x + s * 0.32, y + s * 0.55), (x + s * 0.88, y + s * 0.55), (x + s, y + s * 0.18), (x + s * 0.24, y + s * 0.18)],
           fill=cor, width=lw, joint="curve")
    r = s * 0.09
    for cx in (x + s * 0.40, x + s * 0.80):
        d.ellipse((cx - r, y + s * 0.72 - r, cx + r, y + s * 0.72 + r), fill=cor)


def texto(l1="clica aqui no", l2="CARRINHO LARANJA"):
    """bloco de texto (fica parado). Devolve RGBA 1080 de largura e o y do topo."""
    f1 = SERIF_I(74, 700)
    f2 = SANS(50, 800)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tr = 4
    w2 = sum(tmp.textlength(c, font=f2) for c in l2) + tr * (len(l2) - 1)
    H = 210
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((X_TXT, 30), l1, font=f1, fill=(255, 255, 255, 255))
    x = X_TXT; y2 = 118
    for c in l2:
        d.text((x, y2), c, font=f2, fill=(255, 255, 255, 255)); x += tmp.textlength(c, font=f2) + tr
    _cart(d, int(x + 18), y2 + 4, 58, (255, 255, 255, 255))
    out = _sombra(im)
    topo = PONTA_Y - 150 - H + 20     # texto acima da seta
    return out, topo


def seta():
    """seta laranja para baixo (com sombra), sem deslocamento. Devolve RGBA e (x, y) do canto."""
    w, h = 150, 170
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = w // 2
    haste = 30; cab = 104; alt_cab = 62
    d.rounded_rectangle((cx - haste // 2, 18, cx + haste // 2, h - alt_cab - 14), radius=haste // 2, fill=LARANJA + (255,))
    d.polygon([(cx - cab // 2, h - alt_cab - 22), (cx + cab // 2, h - alt_cab - 22), (cx, h - 14)], fill=LARANJA + (255,))
    # contorno branco fino para destacar em fundo claro (parede de mármore)
    a = np.array(im)[..., 3]
    borda = np.array(Image.fromarray(a).filter(ImageFilter.MaxFilter(7)))
    base = Image.new("RGBA", (w, h), (255, 255, 255, 0)); base.putalpha(Image.fromarray(borda))
    base.alpha_composite(im)
    out = _sombra(base)
    return out, (SETA_X - w // 2, PONTA_Y - h + 14)


def balanco(t, s):
    """deslocamento vertical da seta: entra descendo e depois balança devagar (para baixo = em direção ao carrinho)."""
    k = min(1.0, max(0.0, (t - s) / 0.35)); k = k * k * (3 - 2 * k)
    return int(-40 * (1 - k) + 16 * (0.5 - 0.5 * np.cos((t - s) * 2 * np.pi / 0.9)))


# ---- versão discreta (13/12, pedido dela: "algo discreto na seta laranja", ex.: "confere seu tamanho aqui") ----
def texto_discreto(l="confere seu tamanho aqui"):
    """uma linha só, em itálico (Cormorant), menor; sem caixa alta e sem ícone. Devolve RGBA e y do topo."""
    f = SERIF_I(int(os.environ.get("SETAD_TAM", "60")), 700)
    H = 120
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((X_TXT, 24), l, font=f, fill=(255, 255, 255, 255))
    out = _sombra(im)
    topo = PONTA_Y - 112 - H + 18
    return out, topo


def seta_discreta():
    """seta laranja menor (70%), mesma ponta (logo acima do link do produto)."""
    im, (x, y) = seta()
    k = 0.7
    pil = Image.fromarray(im).resize((int(im.shape[1] * k), int(im.shape[0] * k)), Image.LANCZOS)
    out = np.array(pil)
    return out, (SETA_X - out.shape[1] // 2, PONTA_Y - out.shape[0] + 10)
