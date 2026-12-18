"""Gera index.html a partir de _tools/molde.html e _src/letra.json.

Rodar da raiz do repositorio:  python3 _tools/build.py
(antes, se a letra ou o audio mudarem:  python3 _tools/alinha.py)
"""
import json, re, wave
import numpy as np

URL = "https://dpshow.github.io/declauded/"

molde = open("_tools/molde.html", encoding="utf-8").read()
dados = json.load(open("_src/letra.json", encoding="utf-8"))

# ---- os limites do grave, medidos neste audio ------------------------------
# Imita o AnalyserNode do navegador: fftSize 256, janela Blackman, dB de
# -100 a -30 mapeado para 0..255, media dos bins 1 a 4. O piso e o percentil
# 30 e o teto o 98: a trupe fica parada no miolo calmo e pula na batida.
with wave.open("_src/voz16k.wav") as f:
    sr = f.getframerate()
    a = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(float) / 32768
# o navegador toca a 48 kHz: o bin k cobre k*187.5 Hz. A 16 kHz, 256 pontos
# dariam 62.5 Hz por bin; para cobrir as mesmas frequencias, fft de 86 pontos.
N = 86
win = np.blackman(N)
vals = []
for i in range(0, len(a) - N, sr // 30):
    X = np.abs(np.fft.rfft(a[i:i + N] * win)) / N
    db = 20 * np.log10(np.maximum(X, 1e-12))
    b = np.clip((db + 100) / 70 * 255, 0, 255)
    vals.append(b[1:5].mean())
vals = np.array(vals)
low, top = np.percentile(vals, 30), np.percentile(vals, 98)

dur = dados["dur"]
html = (molde
        .replace("__LETRA__", json.dumps(dados, ensure_ascii=False, separators=(",", ":")))
        .replace("__URL__", URL)
        .replace("__DUR__", f"{int(dur // 60)}:{int(dur % 60):02d}")
        .replace("__LOW__", f"{low:.0f}")
        .replace("__SPAN__", f"{max(20, top - low):.0f}"))
# carimbo de versao na midia: o Pages guarda arquivo em cache por 10 min, e
# sem isso uma troca de video com o mesmo nome demora a aparecer
import hashlib
for arq in ("troupe.mp4", "troupe.webp", "what-the-claude.m4a", "share.jpg"):
    v = hashlib.md5(open(arq, "rb").read()).hexdigest()[:8]
    html = re.sub(r'(?<=[="/])' + re.escape(arq) + r'(?=")', f"{arq}?v={v}", html)
assert not re.search(r"__[A-Z]{2,}__", html), "placeholder sobrando"
open("index.html", "w", encoding="utf-8").write(html)
print(f"index.html {len(html)/1024:.1f} KB · grave {low:.0f}..{top:.0f}")
