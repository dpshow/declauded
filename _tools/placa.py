"""Poe o THANK YOU! na placa da ringmaster, quadro a quadro.

O video limpo (Post Christmas - Clean Loop.mp4) veio com a placa em branco.
Para cada quadro:
  1. mascara do papel (creme) numa janela em volta da placa;
  2. uma reta por lado (esquerdo, direito, alto, baixo), ajustada so nos
     trechos que o papel encosta de verdade — maos, laco e cavalo ficam fora
     por descarte de pontos fora da reta;
  3. os quatro cantos = cruzamento das retas, suavizados no tempo (o video e
     um loop, entao a media e circular);
  4. o PNG do texto vai em perspectiva para dentro da placa e so pinta onde
     ha papel: maos e laco continuam na frente. A letra herda a luz do papel
     (cor da letra x luminancia do papel / luminancia media do papel).

Uso:  python3 _tools/placa.py ORIGEM.mp4 TEXTO.png SAIDA.mp4 [debug_dir]
Grava SAIDA em 1080x1440, x264 crf 12 (mestre: o recorte da web e o GIF do
e-mail saem dele).
"""
import sys, subprocess, json
import cv2
import numpy as np

SRC, PNG, OUT = sys.argv[1:4]
DBG = sys.argv[4] if len(sys.argv) > 4 else None

# janela da placa no quadro cheio (1080x1440), com folga
X0, Y0, X1, Y1 = 400, 650, 620, 910


def papel(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (5, 12, 165), (35, 95, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2:
        return None
    i = 1 + np.argmax(st[1:, 4])
    return (lab == i).astype(np.uint8) * 255


def reta(pts, eixo):
    """pts: Nx2 (x,y). eixo 'v' ajusta x = a*y + b; 'h' ajusta y = a*x + b.
    Ajuste iterativo descartando o que se afasta mais de 2px."""
    p = np.asarray(pts, float)
    if eixo == 'v':
        t, s = p[:, 1], p[:, 0]
    else:
        t, s = p[:, 0], p[:, 1]
    keep = np.ones(len(t), bool)
    for _ in range(6):
        a, b = np.polyfit(t[keep], s[keep], 1)
        r = np.abs(s - (a * t + b))
        lim = max(1.5, np.percentile(r[keep], 60) * 1.5)
        novo = r < lim
        if novo.sum() < 10 or (novo == keep).all():
            break
        keep = novo
    return a, b


def cruza(v, h):
    # x = av*y + bv ; y = ah*x + bh
    av, bv = v
    ah, bh = h
    y = (ah * bv + bh) / (1 - ah * av)
    x = av * y + bv
    return x, y


def cantos(mask):
    ys, xs = np.nonzero(mask)
    top, bot = ys.min(), ys.max()
    H = bot - top
    L, R = [], []
    for y in range(int(top + H * .08), int(bot - H * .08)):
        row = np.nonzero(mask[y])[0]
        if len(row):
            L.append((row.min(), y)); R.append((row.max(), y))
    vl, vr = reta(L, 'v'), reta(R, 'v')
    # o cavalo encosta na direita e entra na mascara: o alto e o baixo sao
    # amostrados so ENTRE as bordas laterais ja achadas, e so onde a borda
    # esta livre — em cima depois do laco, embaixo entre o chapeu do
    # cachorro e o cavalo
    ym = (top + bot) / 2
    xl = vl[0] * ym + vl[1]; xr = vr[0] * ym + vr[1]
    T, B = [], []
    for x in range(int(xl + (xr - xl) * .40), int(xl + (xr - xl) * .88)):
        col = np.nonzero(mask[:, x])[0]
        if len(col): T.append((x, col.min()))
    for x in range(int(xl + (xr - xl) * .35), int(xl + (xr - xl) * .85)):
        col = np.nonzero(mask[:, x])[0]
        if len(col): B.append((x, col.max()))
    ht, hb = reta(T, 'h'), reta(B, 'h')
    return np.array([cruza(vl, ht), cruza(vr, ht), cruza(vr, hb), cruza(vl, hb)])


cap = cv2.VideoCapture(SRC)
quadros = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    quadros.append(f)
N = len(quadros)

C = []
for f in quadros:
    m = papel(f[Y0:Y1, X0:X1])
    C.append(cantos(m) + [X0, Y0])
C = np.array(C)                       # N x 4 x 2
# suavizacao circular (o video e loop): media de 5 quadros
K = 2
Cs = np.mean([np.roll(C, k, axis=0) for k in range(-K, K + 1)], axis=0)
print("placa, quadro 0:", np.round(Cs[0], 1).tolist())
print("movimento max dos cantos (px):", np.round(np.ptp(Cs, axis=0).max(), 1))

# ---- o texto -------------------------------------------------------------
txt = cv2.imread(PNG, cv2.IMREAD_UNCHANGED)          # BGRA
th, tw = txt.shape[:2]
cor = txt[..., :3][txt[..., 3] > 200].mean(0)       # BGR da letra
alpha_src = txt[..., 3].astype(np.float32) / 255

# onde o texto fica dentro da placa (coordenadas normalizadas u,v da placa)
MU = 0.13                                            # margem lateral
def dentro(q):
    tl, tr, br, bl = q
    larg = np.linalg.norm(tr - tl); alt = np.linalg.norm(bl - tl)
    w = 1 - 2 * MU
    h = w * larg / alt * th / tw                     # mantem a proporcao do PNG
    v0 = (1 - h) / 2 + 0.03                          # um tico abaixo do centro: o laco fica livre
    def P(u, v):
        top = tl + (tr - tl) * u; bot = bl + (br - bl) * u
        return top + (bot - top) * v
    return np.float32([P(MU, v0), P(1 - MU, v0), P(1 - MU, v0 + h), P(MU, v0 + h)])

SS = 4                                               # supersample do warp
src = np.float32([[0, 0], [tw, 0], [tw, th], [0, th]])

proc = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
     "-s", "1080x1440", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "slow",
     "-crf", "12", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT],
    stdin=subprocess.PIPE)

for n, f in enumerate(quadros):
    q = Cs[n]
    dst = dentro(q)
    x0, y0 = np.floor(dst.min(0) - 4).astype(int)
    x1, y1 = np.ceil(dst.max(0) + 4).astype(int)
    w, h = x1 - x0, y1 - y0
    Hm = cv2.getPerspectiveTransform(src, np.float32((dst - [x0, y0]) * SS))
    a = cv2.warpPerspective(alpha_src, Hm, (w * SS, h * SS), flags=cv2.INTER_LINEAR)
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    reg = f[y0:y1, x0:x1].astype(np.float32)
    # so onde ha papel: maos e laco ficam na frente
    pm = papel(f[y0 - 2:y1 + 2, x0 - 2:x1 + 2])
    pm = pm[2:-2, 2:-2] if pm is not None else np.full((h, w), 255, np.uint8)
    pm = cv2.GaussianBlur(pm.astype(np.float32) / 255, (3, 3), 0)
    a = a * pm
    lum = reg.mean(2)
    ref = np.median(lum[pm > .9]) if (pm > .9).any() else lum.mean()
    luz = np.clip(lum / ref, .6, 1.15)[..., None]
    tinta = cor[None, None, :] * luz
    out = reg * (1 - a[..., None]) + tinta * a[..., None]
    g = f.copy()
    g[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)
    proc.stdin.write(g.tobytes())
    if DBG and n % 35 == 0:
        d = g[620:940, 380:660].copy()
        for p in q - [380, 620]:
            cv2.circle(d, tuple(int(v) for v in p), 3, (0, 255, 0), -1)
        cv2.imwrite(f"{DBG}/q{n:03d}.png", cv2.resize(d, None, fx=2, fy=2))
proc.stdin.close(); proc.wait()
print("ok", N, "quadros ->", OUT)
