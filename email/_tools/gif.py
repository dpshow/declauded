"""O GIF da trupe para o e-mail.

Uso: python3 email/_tools/gif.py VIDEO.mp4 SAIDA.gif [fps] [limiar] [largura]

Do video so sai a faixa dos personagens (linhas 243-1026 do quadro 1080x1440,
a mesma faixa que o e-mail recorta da arte do post).

Por que este script existe: direto pelo ffmpeg o GIF dava 8 a 15 MB. Medido,
so 1 a 4% dos pixels mudam de verdade de um quadro para o outro; o resto e
granulacao e o pontilhado de cor mudando sozinhos, e o GIF redesenhava tudo.
Aqui cada pixel CONGELA no valor anterior ate mudar mais que o limiar (a
mascara de mudanca e dilatada pouco: 5x5 inflava cada ponto de confete e
redesenhava 25x mais area),
e o gifski faz a reducao de cores (ver o fim do arquivo).
"""
import os, sys, subprocess
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borda import esfuma, campo

ARTE = ("/Users/felipeprecoma/Documents/FELIPE/_CLIENTES/D&P/D&P Show/"
        "DP1000 Holiday Social Media Blast/_2026/12 DECEMBER/Post Christmas.jpg")

SRC, OUT = sys.argv[1:3]
FPS = float(sys.argv[3]) if len(sys.argv) > 3 else 12
T = int(sys.argv[4]) if len(sys.argv) > 4 else 10
W = int(sys.argv[5]) if len(sys.argv) > 5 else 640
KD = int(sys.argv[6]) if len(sys.argv) > 6 else 3   # dilatacao da mascara
Y0, Y1 = 243, 1026   # multiplos de 27: em 640 de largura viram 144 e 608, sem meio pixel
H = round(W * (Y1 - Y0) / 1080)

cap = cv2.VideoCapture(SRC)
src_fps = cap.get(cv2.CAP_PROP_FPS)
todos = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    todos.append(f)
# reamostra no tempo pegando o quadro mais proximo
n = int(round(len(todos) / src_fps * FPS))
idx = [min(len(todos) - 1, int(round(i * src_fps / FPS))) for i in range(n)]
quadros = [cv2.resize(todos[i][Y0:Y1], (W, H), interpolation=cv2.INTER_AREA) for i in idx]

# Base = mediana de cada pixel no tempo: tira a granulacao do video (que
# piscava em todo pixel parado e virava "areia" no GIF). Um pixel so sai da
# base quando o quadro se afasta dela mais que o limiar: e o que se move.
base = np.median(np.stack(quadros), axis=0).astype(np.uint8)

# O video decodifica uns 8 niveis mais escuro que o jpg da arte, e o GIF
# destoava das fatias vizinhas. Calibra o video PELA ARTE: um ajuste afim por
# canal (ganho + deslocamento), por minimos quadrados nos pixels em que os dois
# concordam (fora a placa, que no video brilha).
arte = cv2.cvtColor(np.asarray(Image.open(ARTE).convert("RGB")), cv2.COLOR_RGB2BGR)
arte = cv2.resize(arte[Y0:Y1], (W, H), interpolation=cv2.INTER_AREA).astype(float)
b = base.astype(float)
ok = np.ones(b.shape[:2], bool)
for _ in range(3):
    coef = []
    for c in range(3):
        A = np.stack([b[..., c][ok], np.ones(ok.sum())], 1)
        coef.append(np.linalg.lstsq(A, arte[..., c][ok], rcond=None)[0])
    corr = np.stack([b[..., c] * coef[c][0] + coef[c][1] for c in range(3)], -1)
    ok = np.abs(corr - arte).max(2) < 12
print("calibracao BGR:", [(round(g, 3), round(o, 1)) for g, o in coef], f"{100*ok.mean():.0f}% dos pixels casam")
lut = [np.clip(np.arange(256) * g + o + 0.5, 0, 255).astype(np.uint8) for g, o in coef]
calibra = lambda f: np.stack([lut[c][f[..., c]] for c in range(3)], -1)
quadros = [calibra(f) for f in quadros]
base = calibra(base)

# o mesmo desconto de vinheta das fatias (borda.py), no recorte do GIF
arte_full = np.asarray(Image.open(ARTE).convert("RGB"))
D = cv2.resize(campo(arte_full)[Y0:Y1], (W, H), interpolation=cv2.INTER_AREA)[..., ::-1]
desconta = lambda f: np.clip(f.astype(np.float32) - D + 0.5, 0, 255).astype(np.uint8)
quadros = [desconta(f) for f in quadros]
base = desconta(base)
# As primeiras e ultimas linhas do GIF se fundem na arte do jpg (ja
# aplainada): sao as linhas que encostam nas fatias de cima e de baixo, e
# assim a emenda cai em pixel igual dos dois lados.
arteC = np.clip(cv2.resize(arte_full[Y0:Y1].astype(np.float32), (W, H),
                interpolation=cv2.INTER_AREA)[..., ::-1] - D + 0.5, 0, 255)
KV = 16
rampa = np.ones(H, np.float32)
rampa[:KV] = np.linspace(0, 1, KV)
rampa[-KV:] = np.linspace(1, 0, KV)
rampa = rampa[:, None, None]
funde = lambda f: (f.astype(np.float32) * rampa + arteC * (1 - rampa) + 0.5).astype(np.uint8)
base = funde(base)
quadros = [funde(f) for f in quadros]

k = np.ones((KD, KD), np.uint8)
frac = []
saida = []
for f in quadros:
    d = np.abs(f.astype(np.int16) - base.astype(np.int16)).max(2)
    m = (d > T).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))  # tira ponto solto
    m = cv2.dilate(m, k) > 0
    out = base.copy()
    out[m] = f[m]
    frac.append(m.mean())
    saida.append(esfuma(out[..., ::-1])[..., ::-1].copy())

# gifski (motor do pngquant) quantiza muito melhor que o palettegen do
# ffmpeg: com a paleta unica + bayer o elefante e o urso saiam granulados e
# o fundo ganhava aneis de faixa de cor.
import tempfile, glob
Q = int(os.environ.get("GIF_Q", "80"))          # qualidade geral
QM = int(os.environ.get("GIF_QM", "60"))        # qualidade do que se move
QL = int(os.environ.get("GIF_QL", "80"))        # perda LZW
with tempfile.TemporaryDirectory() as tmp:
    for n, f in enumerate(saida):
        cv2.imwrite(f"{tmp}/f{n:04d}.png", f)
    subprocess.run(["gifski", "--quiet", "--fps", str(FPS), "--width", str(W),
                    "--quality", str(Q), "--motion-quality", str(QM),
                    "--lossy-quality", str(QL), "--repeat", "0",
                    "-o", OUT] + sorted(glob.glob(f"{tmp}/f*.png")), check=True)
print(f"{OUT}: {W}x{H}, {len(saida)} quadros a {FPS} fps, limiar {T}, dilatacao {KD}, "
      f"q{Q}/m{QM}/l{QL}, {100*np.mean(frac):.1f}% redesenhado por quadro -> "
      f"{os.path.getsize(OUT)/1e6:.2f} MB")
