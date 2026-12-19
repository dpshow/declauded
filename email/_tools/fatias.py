"""Corta a arte do post em fatias para o e-mail e desenha o botao.

Uso: python3 email/_tools/fatias.py

Fonte: Post Christmas.jpg (1080x1440), a exportacao do .ai. O .ai foi salvo
sem "Create PDF Compatible File" e nao abre fora do Illustrator; se ele mudar,
reexporte o jpg com o mesmo nome e rode de novo.

Os cortes caem em multiplos de 27 da arte de 1080: em 640 de largura (o e-mail)
viram pixel inteiro, e a emenda entre fatias nao abre fio.

    1242-1377 o logo, que SOBE para o topo (Felipe, 18/12)  -> 00-logo.jpg
    54-243    "FROM OUR CIRCUS TO YOURS."                   -> 01-topo.jpg
    243-1026  a trupe, ANIMADA (gif.py, do video)           -> 02-trupe.gif
    1026-1215 "HAPPY HOLIDAYS!"                             -> 03-holidays.jpg
    (novo)    o botao para a musica: fecha a arte            -> 04-ouvir.png
    1386-1440 o pe da arte, ate a borda                     -> 05-pe.jpg
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borda import esfuma, campo, aplana

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = ("/Users/felipeprecoma/Documents/FELIPE/_CLIENTES/D&P/D&P Show/"
       "DP1000 Holiday Social Media Blast/_2026/12 DECEMBER/Post Christmas.jpg")
IMG = os.path.join(ROOT, "img")
FONTE = os.path.expanduser("~/Library/Fonts/BigShoulders_36pt-ExtraBold.ttf")

# O botao segue o player da pagina da musica: corpo vermelho, letra papel,
# o play em acido. Cores da paleta NewColorD&PNov26.
RED = (230, 0, 30)
PAPEL = (250, 245, 235)
ACID = (230, 240, 50)
SOMBRA = (40, 0, 6)        # sombra deslocada, como o player

arte = Image.open(SRC).convert("RGB")
assert arte.size == (1080, 1440), arte.size
# a arte ja sai com a vinheta aplainada nas laterais (borda.py); todas as
# fatias, e as faixas montadas a partir dela, herdam isso
arte = Image.fromarray(aplana(np.asarray(arte), campo(np.asarray(arte))))
os.makedirs(IMG, exist_ok=True)


def salva(im, nome, q=90):
    im = Image.fromarray(esfuma(np.asarray(im.convert("RGB"))))
    p = os.path.join(IMG, nome)
    if nome.endswith(".png"):
        im.save(p, optimize=True)
    else:
        im.save(p, quality=q, optimize=True, progressive=False, subsampling=0)
    print(f"{nome:16} {im.size[0]}x{im.size[1]}  {os.path.getsize(p)/1024:6.1f} KB")


# O logo no topo. A faixa vem do pe da arte, mais clara que o alto dela; as
# primeiras linhas viram um degrade ate a linha 0 da arte, que e o que fica
# acima no e-mail. Embaixo ela emenda na linha 54, do mesmo tom (64,3,11).
logo = np.asarray(arte.crop((0, 1242, 1080, 1377))).astype(float)
topo0 = np.asarray(arte.crop((0, 0, 1080, 1))).astype(float)
K = 30
for y in range(K):
    t = y / K
    logo[y] = topo0[0] * (1 - t) + logo[y] * t
salva(Image.fromarray(logo.round().astype(np.uint8)), "00-logo.jpg")
salva(arte.crop((0, 54, 1080, 243)), "01-topo.jpg")
salva(arte.crop((0, 1026, 1080, 1215)), "03-holidays.jpg")
salva(arte.crop((0, 1386, 1080, 1440)), "05-pe.jpg")

# A faixa do botao: o fundo vazio logo abaixo de "HAPPY HOLIDAYS!" (linhas
# 1200-1230), esticado na vertical. O fundo da arte tem vinheta nas laterais,
# entao uma cor chapada nao casaria com as fatias vizinhas; o proprio fundo casa.
ALT = 216                                  # 27 x 8: vira 128 em 640
# Fundo da faixa: degrade vertical, coluna a coluna, da linha 1214 (logo acima,
# o fim de "HAPPY HOLIDAYS!") a linha 1386 (logo abaixo, o pe da arte). Casa
# com as duas vizinhas e carrega a vinheta das laterais.
de = np.asarray(arte.crop((0, 1214, 1080, 1215))).astype(float)[0]
ate = np.asarray(arte.crop((0, 1386, 1080, 1387))).astype(float)[0]
# a granulacao dessas duas linhas, esticada, virava risco vertical: suaviza
import cv2
de = cv2.GaussianBlur(de[None].astype(np.float32), (0, 0), sigmaX=8, sigmaY=0.1)[0]
ate = cv2.GaussianBlur(ate[None].astype(np.float32), (0, 0), sigmaX=8, sigmaY=0.1)[0]
t = np.linspace(0, 1, ALT)[:, None, None]
faixa = Image.fromarray((de[None] * (1 - t) + ate[None] * t).round().astype(np.uint8))

# O botao e um MINI PLAYER, o mesmo da pagina da musica (Felipe, 18/12):
# caixa vermelha de canto 6 com sombra deslocada, o quadrado acido de play
# (canto 9, triangulo vermelho) e a onda da musica, em papel translucido,
# por tras do texto. Desenhado em 4x e reduzido, para o canto sair liso.
import json
ONDA = json.load(open(os.path.join(os.path.dirname(ROOT), "_src", "letra.json")))["onda"]
RED_DARK = (190, 0, 30)
S = 4
CW, CH = 500, 120                     # a caixa, em unidades da arte de 1080
PL = 80                               # o quadrado de play
PAD = 20
cx0 = (1080 - CW) // 2 - 4
cy0 = (ALT - CH) // 2 - 4

camada = Image.new("RGBA", (1080 * S, ALT * S), (0, 0, 0, 0))
R = lambda *v: [round(x * S) for x in v]


def pinta(desenho):
    """Cada elemento numa camada propria e composto por cima: o ImageDraw
    SUBSTITUI o pixel, e o translucido (sombra, onda) furava o vermelho."""
    c = Image.new("RGBA", camada.size, (0, 0, 0, 0))
    desenho(ImageDraw.Draw(c))
    camada.alpha_composite(c)


pinta(lambda d: d.rounded_rectangle(R(cx0 + 10, cy0 + 10, cx0 + CW + 10, cy0 + CH + 10),
                                    radius=6 * S, fill=(0, 0, 0, 72)))
pinta(lambda d: d.rounded_rectangle(R(cx0, cy0, cx0 + CW, cy0 + CH), radius=6 * S,
                                    fill=RED + (255,), outline=RED_DARK + (255,), width=max(1, S // 2)))
px0, py0 = cx0 + PAD, cy0 + (CH - PL) / 2
pinta(lambda d: d.rounded_rectangle(R(px0 + 7, py0 + 7, px0 + PL + 7, py0 + PL + 7),
                                    radius=9 * S, fill=(0, 0, 0, 56)))
pinta(lambda d: d.rounded_rectangle(R(px0, py0, px0 + PL, py0 + PL), radius=9 * S,
                                    fill=ACID + (255,), outline=RED_DARK + (255,), width=max(1, S // 2)))
# o triangulo do svg da pagina: M8 5 l11 7 -11 7, num quadro de 24
k = PL * 0.46 / 24
ox, oy = px0 + PL / 2 - 13.5 * k, py0 + PL / 2 - 12 * k
pinta(lambda d: d.polygon([tuple(R(ox + 8 * k, oy + 5 * k)), tuple(R(ox + 19 * k, oy + 12 * k)),
                           tuple(R(ox + 8 * k, oy + 19 * k))], fill=RED + (255,)))
# a onda, ocupando o resto da caixa, papel a 20%: mais apagada que na pagina para o texto ler (Felipe, 19/12)
wx0, wx1 = px0 + PL + 24, cx0 + CW - PAD
wy, wh = cy0 + CH / 2, CH - 30
n = len(ONDA)
passo = (wx1 - wx0) / n


def onda(d):
    for i, h in enumerate(ONDA):
        bh = max(3, wh * h / 100)
        x = wx0 + i * passo
        d.rounded_rectangle(R(x, wy - bh / 2, x + passo * 0.6, wy + bh / 2), radius=S,
                            fill=PAPEL + (50,))
pinta(onda)
# o texto por cima da onda
f = ImageFont.truetype(FONTE, 46 * S)
txt = "HO! HO! HIT PLAY!"
_d = ImageDraw.Draw(camada)
tb = _d.textbbox((0, 0), txt, font=f)
tw, th = tb[2] - tb[0], tb[3] - tb[1]
tx = R((wx0 + wx1) / 2)[0] - tw / 2 - tb[0]
ty = R(wy)[0] - th / 2 - tb[1]
pinta(lambda d: d.text((tx, ty), txt, font=f, fill=PAPEL + (255,)))

camada = camada.resize((1080, ALT), Image.LANCZOS)
faixa = faixa.convert("RGBA")
faixa.alpha_composite(camada)
faixa = faixa.convert("RGB")
salva(faixa, "04-ouvir.png")

# O fio que separa a arte do rodape: imagem, nao borda, para o Gmail nao
# inverter a cor dele no tema escuro.
fio = Image.new("RGB", (1120, 2), (110, 32, 42))
fio.save(os.path.join(IMG, "fio.png"), optimize=True)
