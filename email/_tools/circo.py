"""O GIF da opcao B do e-mail: a cena do circo do filme no lugar da trupe.

Uso: python3 email/_tools/circo.py [fps] [qualidade]

A cena e o plano em que o Papai Noel e a Ringmaster levantam os chapeus com
a trupe, confete caindo (2:27.5 a 2:31.7 do WTC_Main; o mesmo quadro de
2:30 e o poster da pagina do filme). Laco de 3 s: os ultimos 0.5 s se
fundem no comeco, e o confete nao pula.

Montagem, em 640 x 496 (496 = 837 na arte de 1080):
- fundo: degrade entre a ultima linha de 01-topo e a primeira de
  03-holidays, para as costuras com as fatias vizinhas sumirem;
- moldura de bengala doce (listras vermelho/papel a 45 graus), como o
  cartao da pagina do filme, com a sombra dura da casa;
- dentro, o filme recortado do cavalo a rena (x 139 a 1781 do quadro);
- por cima, o play da pagina (quadrado acido, triangulo vermelho), embaixo
  no centro, sobre o picadeiro: diz que e um video, nao uma animacao.
O Outlook mostra so o primeiro quadro: ele precisa funcionar sozinho.
"""
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "img")
VIDEO = os.path.join(os.path.dirname(ROOT), "film", "what-the-claude.mp4")
OUT = os.path.join(IMG, "02b-circo.gif")

# 10 fps e qualidade 60: 1.8 MB. Ampliado, 60 e 70 nao se distinguem; 8 fps
# pesa menos mas o confete e os chapeus travam (comparado em 21/12)
FPS = int(sys.argv[1]) if len(sys.argv) > 1 else 10
QUAL = sys.argv[2] if len(sys.argv) > 2 else "60"
T0, FUNDE = 148.0, 0.5                 # comeco, fusao no fim
DUR = float(os.environ.get("CIRCO_DUR", "2.0"))   # o laco: 2 s, 1.2 MB (Felipe, 21/12)

# A faixa DOG & PONY encosta no topo do quadro do video, e o Felipe quis a
# arte mais baixa (21/12). Acima dela o video nao tem nada: o topo da tenda
# foi estendido uma vez, parado, pelo Nano Banana 3 sobre o quadro de 2:30
# (_src/circo-topo-estendido.png: 1642 x 1232, as 152 linhas de cima sao a
# extensao, o resto e o quadro original, alinhado ao pixel). Cada quadro do
# GIF usa essa extensao em cima e o video vivo embaixo, fundidos nas linhas
# 0 a 40 do video, onde so ha lona e o varao, que nao mexem.
EXT = os.path.join(ROOT, "_src", "circo-topo-estendido.png")
EXT_H = 152

W, H = 640, 496                       # 496 = 837 na arte de 1080
BX, BY, BW, BH = 20, 14, 600, 436     # a moldura
LIST = 8                              # largura da listra da moldura
IX, IY, IW, IH = BX + LIST, BY + LIST, BW - 2 * LIST, BH - 2 * LIST   # 584 x 420
CX0 = 139; CW = 1642                  # recorte: do cavalo a rena
CH = round(CW * IH / IW)              # 1181 linhas: 100 de extensao + 1081
S = 4                                  # desenho em 4x, reduzido no fim

RED, RED_DARK, PAPEL, ACID = (230, 0, 30), (190, 0, 30), (250, 245, 235), (230, 240, 50)


def fundo():
    topo = Image.open(os.path.join(IMG, "01-topo.jpg")).convert("RGB")
    hol = Image.open(os.path.join(IMG, "03-holidays.jpg")).convert("RGB")
    a = np.asarray(topo.resize((W, round(topo.height * W / topo.width)), Image.LANCZOS))[-1].astype(float)
    b = np.asarray(hol.resize((W, round(hol.height * W / hol.width)), Image.LANCZOS))[0].astype(float)
    t = np.linspace(0, 1, H)[:, None, None]
    return a[None] * (1 - t) + b[None] * t


def base():
    """Fundo, sombra e moldura: tudo o que nao mexe."""
    img = Image.fromarray(fundo().round().astype(np.uint8)).convert("RGBA").resize((W * S, H * S))
    def camada(f):
        c = Image.new("RGBA", img.size, (0, 0, 0, 0)); f(ImageDraw.Draw(c)); return c
    R = lambda *v: [x * S for x in v]
    img = Image.alpha_composite(img, camada(lambda d: d.rounded_rectangle(
        R(BX + 8, BY + 8, BX + BW + 8, BY + BH + 8), radius=10 * S, fill=(0, 0, 0, 72))))
    # listras: um quadrado grande de listras, recortado pela forma da moldura
    lis = Image.new("RGBA", img.size, PAPEL + (255,))
    d = ImageDraw.Draw(lis)
    p = 12 * S
    for k in range(-H * S, W * S + H * S, 2 * p):
        d.polygon([(k, 0), (k + p, 0), (k + p + H * S, H * S), (k + H * S, H * S)], fill=RED + (255,))
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle(R(BX, BY, BX + BW, BY + BH), radius=10 * S, fill=255)
    img.paste(lis, (0, 0), m)
    img = img.resize((W, H), Image.LANCZOS).convert("RGB")
    return img


def play():
    """O chip de play, em RGBA, para colar em cada quadro."""
    PL = 60
    c = Image.new("RGBA", ((PL + 10) * S, (PL + 10) * S), (0, 0, 0, 0))
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([6 * S, 6 * S, (PL + 6) * S, (PL + 6) * S], radius=7 * S, fill=(0, 0, 0, 70))
    c = Image.alpha_composite(c, sh)
    d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, PL * S, PL * S], radius=7 * S, fill=ACID + (255,),
                        outline=RED_DARK + (255,), width=max(1, S // 2))
    k = PL * 0.46 / 24 * S          # o triangulo da pagina: M8 5 l11 7 -11 7
    ox, oy = PL * S / 2 - 12 * k + 1.5 * S, PL * S / 2 - 12 * k
    d.polygon([(ox + 8 * k, oy + 5 * k), (ox + 19 * k, oy + 12 * k), (ox + 8 * k, oy + 19 * k)], fill=RED + (255,))
    return c.resize((PL + 10, PL + 10), Image.LANCZOS)


def quadros():
    n = round((DUR + FUNDE) * FPS)
    tmp = tempfile.mkdtemp()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(T0), "-i", VIDEO,
                    "-frames:v", str(n), "-vf", f"fps={FPS},crop={CW}:1080:{CX0}:0",
                    os.path.join(tmp, "f%03d.png")], check=True)
    ext = np.asarray(Image.open(EXT).convert("RGB")).astype(float)
    alto = CH - 1080                                  # linhas de extensao no recorte
    topo = ext[EXT_H - alto:EXT_H + 40]               # extensao + 40 linhas para fundir
    w = np.clip((np.arange(alto + 40) - alto) / 40, 0, 1)[:, None, None]
    fs = []
    for i in range(1, n + 1):
        v = np.asarray(Image.open(os.path.join(tmp, f"f{i:03d}.png")).convert("RGB")).astype(float)
        c = np.empty((CH, CW, 3)); c[alto:] = v[:CH - alto]
        c[:alto + 40] = topo * (1 - w) + np.vstack([np.zeros((alto, CW, 3)), v[:40]]) * w
        im = Image.fromarray(c.round().astype(np.uint8)).resize((IW, IH), Image.LANCZOS)
        fs.append(np.asarray(im).astype(float))
    L, F = round(DUR * FPS), round(FUNDE * FPS)
    out = []
    for k in range(L):
        a = fs[k + F]
        if k >= L - F:                       # funde no comeco do laco
            j = k - (L - F)
            w = (j + 1) / (F + 1)
            a = a * (1 - w) + fs[j] * w
        out.append(a.round().astype(np.uint8))
    return out


def fio():
    """O fio acima do rodape, na opcao B: uma listra de bengala doce mais fina
    que a moldura (5 px contra 8), mesmo vermelho, mesmo papel, mesma diagonal."""
    w, h, p = 1120, 10, 12                # em 2x: aparece com 560 x 5
    im = Image.new("RGB", (w, h), PAPEL)
    d = ImageDraw.Draw(im)
    for k in range(-h, w + h, 2 * p):
        d.polygon([(k, 0), (k + p, 0), (k + p + h, h), (k + h, h)], fill=RED)
    im.save(os.path.join(IMG, "fio-bengala.png"), optimize=True)


def main():
    fio()
    b, pl = base(), play()
    tmp = tempfile.mkdtemp()
    nomes = []
    for i, q in enumerate(quadros()):
        f = b.copy()
        f.paste(Image.fromarray(q), (IX, IY))
        f = f.convert("RGBA")
        # o play em cima da borda de baixo, metade na foto, metade fora
        f.alpha_composite(pl, (W // 2 - 30, BY + BH - LIST // 2 - 30))
        p = os.path.join(tmp, f"q{i:03d}.png")
        f.convert("RGB").save(p)
        nomes.append(p)
    subprocess.run(["gifski", "--fps", str(FPS), "--quality", QUAL, "--width", str(W),
                    "-o", OUT] + nomes, check=True, capture_output=True)
    Image.open(nomes[0]).save(os.path.join(tmp, "primeiro.png"))
    print(f"{OUT}  {len(nomes)} quadros  {os.path.getsize(OUT)/1e6:.2f} MB  (primeiro: {tmp}/primeiro.png)")


main()
