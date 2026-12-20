"""Gera film/index.html a partir de _tools/molde-filme.html e _src/letra.json.

Rodar da raiz do repositorio:  python3 _tools/build_filme.py

O video (film/what-the-claude.mp4) e o WTC_Main.mp4 do After Effects em
versao web: x264 em duas passadas a 2900k, AAC 160k, 88 MB, abaixo do limite
de 100 MB por arquivo do GitHub. Comando no README.
Fontes, favicon, logo e a mascara da entrada vem da pagina da musica, uma
pasta acima, e sao lidos do molde dela para nao haver duas copias.
"""
import json, re, hashlib

URL = "https://dpshow.github.io/declauded/film/"
OFFSET = 0.02   # a trilha do video esta 0.02 s depois da musica (correlacao)

musica = open("_tools/molde.html", encoding="utf-8").read()
molde = open("_tools/molde-filme.html", encoding="utf-8").read()
dados = json.load(open("_src/letra.json", encoding="utf-8"))

for l in dados["linhas"]:
    l["s"] = round(l["s"] + OFFSET, 2); l["e"] = round(l["e"] + OFFSET, 2)
    l["w"] = [[w, round(a + OFFSET, 2), round(b + OFFSET, 2)] for w, a, b in l["w"]]
dados = {"linhas": dados["linhas"]}

def trecho(ini, fim):
    a = musica.index(ini); b = musica.index(fim, a)
    return musica[a:b]

fontes = trecho("@font-face{", "\n/* ---------- tokens").rstrip()
fontes = fontes.replace("url('fonts/", "url('../fonts/")
introcss = trecho("/* ---------- the entrance", "\n/* ---------- breakpoints").rstrip()
introcss = introcss.replace("url('intro-mark.svg')", "url('../intro-mark.svg')")
sprite = trecho('<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0"', "</svg>") + "</svg>"
a = musica.index("/* ------------------------------------------------------------------ entrance")
introjs = "<script>\n" + musica[a:musica.index("</script>", a)] + "</script>"

# a neve: o script do molde da musica, e os limites do grave medidos como
# no build.py (o audio e o mesmo da musica)
a = musica.index("<script>\n/* ------------------------------------------------------------------- snow")
neve = musica[a:musica.index("</script>", a)] + "</script>"
import wave
import numpy as np
with wave.open("_src/voz16k.wav") as f:
    sr = f.getframerate()
    som = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(float) / 32768
N = 86
win = np.blackman(N)
vals = []
for i in range(0, len(som) - N, sr // 30):
    X = np.abs(np.fft.rfft(som[i:i + N] * win)) / N
    db = 20 * np.log10(np.maximum(X, 1e-12))
    vals.append(np.clip((db + 100) / 70 * 255, 0, 255)[1:5].mean())
low, top = np.percentile(vals, 30), np.percentile(vals, 98)

dur = 229.58
html = (molde
        .replace("__FONTES__", fontes)
        .replace("__INTROCSS__", introcss)
        .replace("__INTROJS__", introjs)
        .replace("__NEVE__", neve)
        .replace("__LOW__", f"{low:.0f}")
        .replace("__SPAN__", f"{max(20, top - low):.0f}")
        .replace("__SPRITE__", sprite)
        .replace("__LETRA__", json.dumps(dados, ensure_ascii=False, separators=(",", ":")))
        .replace("__OFFSET__", f"{OFFSET:.2f}")
        .replace("__URL__", URL)
        .replace("__ISO__", f"PT{int(dur // 60)}M{round(dur % 60)}S")
        .replace("__DUR__", f"{int(dur // 60)}:{int(dur % 60):02d}"))
for arq in ("what-the-claude.mp4", "poster.webp", "share.jpg"):
    v = hashlib.md5(open("film/" + arq, "rb").read()).hexdigest()[:8]
    html = re.sub(r'(?<=[="/])' + re.escape(arq) + r'(?=")', f"{arq}?v={v}", html)
assert not re.search(r"__[A-Z]{2,}__", html), "placeholder sobrando"
open("film/index.html", "w", encoding="utf-8").write(html)
print(f"film/index.html {len(html)/1024:.1f} KB")
