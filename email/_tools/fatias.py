"""Corta a arte do post em fatias para o e-mail e desenha o botao.

Uso: python3 email/_tools/fatias.py

Fonte: Post Christmas.jpg (1080x1440), a exportacao do .ai. O .ai foi salvo
sem "Create PDF Compatible File" e nao abre fora do Illustrator; se ele mudar,
reexporte o jpg com o mesmo nome e rode de novo.

Os cortes caem em multiplos de 27 da arte de 1080: em 640 de largura (o e-mail)
viram pixel inteiro, e a emenda entre fatias nao abre fio.

    0-243     topo: "FROM OUR CIRCUS TO YOURS."           -> 01-topo.jpg
    243-1026  a trupe, ANIMADA (gif.py, do video)           -> 02-trupe.gif
    1026-1215 "HAPPY HOLIDAYS!"                             -> 03-holidays.jpg
    (novo)    o botao para a musica, numa faixa de fundo    -> 04-ouvir.png
    1215-1440 o logo                                        -> 05-logo.jpg
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borda import esfuma

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = ("/Users/felipeprecoma/Documents/FELIPE/_CLIENTES/D&P/D&P Show/"
       "DP1000 Holiday Social Media Blast/_2026/12 DECEMBER/Post Christmas.jpg")
IMG = os.path.join(ROOT, "img")
FONTE = os.path.expanduser("~/Library/Fonts/BigShoulders_36pt-ExtraBold.ttf")

ACID = (230, 240, 50)
VINHO = (80, 10, 20)       # texto do botao, da paleta NewColorD&PNov26
SOMBRA = (40, 0, 6)        # sombra deslocada, como o botao de play da pagina

arte = Image.open(SRC).convert("RGB")
assert arte.size == (1080, 1440), arte.size
os.makedirs(IMG, exist_ok=True)


def salva(im, nome, q=90):
    im = Image.fromarray(esfuma(np.asarray(im.convert("RGB"))))
    p = os.path.join(IMG, nome)
    if nome.endswith(".png"):
        im.save(p, optimize=True)
    else:
        im.save(p, quality=q, optimize=True, progressive=False, subsampling=0)
    print(f"{nome:16} {im.size[0]}x{im.size[1]}  {os.path.getsize(p)/1024:6.1f} KB")


salva(arte.crop((0, 0, 1080, 243)), "01-topo.jpg")
salva(arte.crop((0, 1026, 1080, 1215)), "03-holidays.jpg")
salva(arte.crop((0, 1215, 1080, 1440)), "05-logo.jpg")

# A faixa do botao: o fundo vazio logo abaixo de "HAPPY HOLIDAYS!" (linhas
# 1200-1230), esticado na vertical. O fundo da arte tem vinheta nas laterais,
# entao uma cor chapada nao casaria com as fatias vizinhas; o proprio fundo casa.
ALT = 216                                  # 27 x 8: vira 128 em 640
faixa = arte.crop((0, 1200, 1080, 1230)).resize((1080, ALT), Image.BICUBIC)

# a borda de cima e de baixo da faixa repete exatamente as linhas vizinhas
faixa.paste(arte.crop((0, 1214, 1080, 1215)), (0, 0))
faixa.paste(arte.crop((0, 1215, 1080, 1216)), (0, ALT - 1))

d = ImageDraw.Draw(faixa)
f = ImageFont.truetype(FONTE, 58)
txt = "LISTEN TO OUR HOLIDAY SONG"
tb = d.textbbox((0, 0), txt, font=f)
tw, th = tb[2] - tb[0], tb[3] - tb[1]
TRI = 30                                   # largura do triangulo de play
GAP = 22
PADX, BH = 48, 108
bw = PADX + TRI + GAP + tw + PADX
x0 = (1080 - bw) // 2
y0 = (ALT - BH) // 2 - 4
SH = 10
d.rectangle((x0 + SH, y0 + SH, x0 + bw + SH, y0 + BH + SH), fill=SOMBRA)
d.rectangle((x0, y0, x0 + bw, y0 + BH), fill=ACID)
cy = y0 + BH / 2
tx = x0 + PADX
d.polygon([(tx, cy - 18), (tx, cy + 18), (tx + TRI, cy)], fill=VINHO)
d.text((tx + TRI + GAP - tb[0], cy - th / 2 - tb[1]), txt, font=f, fill=VINHO)
salva(faixa, "04-ouvir.png")
