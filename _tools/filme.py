"""troupe.mp4 e troupe.webp: a trupe atras do player, com a vinheta aplainada.

Uso: python3 _tools/filme.py "<Post Christmas - Thank You Glow Loop.mp4>" [T]

O fundo do video tem vinheta (#3e010a a #51080f nas bordas do recorte), e o
brilho atras dele na pagina e uma cor so: em volta da trupe aparecia um
retangulo (Felipe, 18/12). Aqui o fundo do video e estimado sem os personagens
(um campo suave, a partir da mediana dos quadros) e puxado para a cor T nas
laterais e no topo, com peso 1 na borda e 0 a 32% para dentro. O brilho no
miolo, atras da trupe, continua. O pe do quadro fica atras do player.

T e dado como o ffmpeg/OpenCV le o pixel. O navegador decodifica um pouco
diferente: depois de gerar, meça no navegador (canvas) a cor da borda e use
ela no halo .gg__band do molde.
"""
import subprocess, sys
import cv2
import numpy as np

SRC = sys.argv[1]
T = np.array([int(sys.argv[2][i:i + 2], 16) for i in (5, 3, 1)] if len(sys.argv) > 2
             else [16, 4, 76], np.float32)          # BGR; padrao #4c0410
X0, Y0, W, H = 0, 200, 1080, 900
DENTRO = 0.32

cap = cv2.VideoCapture(SRC)
fps = cap.get(cv2.CAP_PROP_FPS)
quadros = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    quadros.append(f[Y0:Y0 + H, X0:X0 + W])
med = np.median(np.stack(quadros[::5]), axis=0).astype(np.float32)

b, g, r = med[..., 0], med[..., 1], med[..., 2]
fundo = ((r < 115) & (g < 22) & (b < 32)).astype(np.float32)
fundo = cv2.erode(fundo, np.ones((5, 5), np.uint8))
s = 45
peso = cv2.GaussianBlur(fundo, (0, 0), s)
B = np.stack([cv2.GaussianBlur(med[..., c] * fundo, (0, 0), s) for c in range(3)], -1)
B = B / np.maximum(peso, 1e-3)[..., None]

x = np.arange(W, dtype=np.float32)
tx = np.clip(np.minimum(x, W - 1 - x) / (W * DENTRO), 0, 1)
y = np.arange(H, dtype=np.float32)
ty = np.clip(y / (H * DENTRO), 0, 1)
t = np.minimum(tx[None, :], ty[:, None])
t = t * t * (3 - 2 * t)
D = (B - T) * (1 - t)[..., None]

enc = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
     "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
     # matriz BT.709 na conversao E na etiqueta: sem isso o ffmpeg convertia em
     # BT.601 e o navegador (que le video HD como 709) mostrava outra cor
     "-vf", "scale=out_color_matrix=bt709:out_range=tv",
     "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
     "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-pix_fmt", "yuv420p",
     "-movflags", "+faststart", "troupe.mp4"], stdin=subprocess.PIPE)
primeiro = None
for f in quadros:
    o = np.clip(f.astype(np.float32) - D + 0.5, 0, 255).astype(np.uint8)
    if primeiro is None:
        primeiro = o
    enc.stdin.write(o.tobytes())
enc.stdin.close(); enc.wait()
cv2.imwrite("troupe.webp", primeiro, [cv2.IMWRITE_WEBP_QUALITY, 80])
print("troupe.mp4 e troupe.webp:", len(quadros), "quadros; borda puxada para",
      "#%02x%02x%02x" % (int(T[2]), int(T[1]), int(T[0])))
