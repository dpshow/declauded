"""Monta _src/letra.json: a letra da Suno com tempo por palavra.

A Suno entrega a letra certa e o tempo de cada LINHA (letra.srt, tirado do
proprio .m4a). O whisper entrega o tempo de cada PALAVRA, mas erra palavra.
Entao a letra e sempre a da Suno; do whisper so se aproveita o relogio:
as palavras sao casadas pelo texto (difflib) e um casamento so vale se cair
dentro da janela da linha. Palavra sem par e interpolada entre as vizinhas.

Tambem gera a onda: 120 picos (RMS) do audio.
"""
import json, re, difflib, wave
import numpy as np

SRT = "_src/letra.srt"
WHI = "_src/whisper.json"
WAV = "_src/voz16k.wav"
OUT = "_src/letra.json"

# Rotulos de secao: o que a Suno escreve entre colchetes, enxugado.
# Efeito sonoro que nao abre secao fica de fora.
SECOES = {
    "Intro": "Intro", "Verse 1": "Verse 1", "Pre-Chorus": "Pre-chorus",
    "Chorus": "Chorus", "Verse 2": "Verse 2", "Bridge": "Bridge",
    "Final verse": "Final verse", "Final chorus": "Final chorus",
    "Big orchestral finish": "Encore",
}
QUEM = re.compile(r"^(Santa, quietly|Entire crew|Santa|Elf|Crew):\s*")


def ts(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower().replace("’", "'"))


# Titulos de secao que a Suno as vezes escreve SEM colchete (versao 2 da
# musica, 18/12): uma linha que e so o nome da secao nao e letra.
NUAS = {"Verse 1", "Pre-Chorus", "Chorus", "Verse 2", "Final verse",
        "Bridge", "Final chorus"}
# Secoes que a versao 2 deixou sem titulo: abrem na linha indicada.
ABRE = {"Can you make it bigger?": "Bridge", "Ho! Ho! Here we go!": "Final chorus"}
# Rubrica que na verdade e FALADA na musica: vira linha, com quem fala.
FALADA = re.compile(r"^\[Robotic voice:\s*[“\"](.*?)[”\"]\]$")

blocos = open(SRT, encoding="utf-8").read().strip().split("\n\n")
linhas, sec = [], ""
for b in blocos:
    p = b.split("\n")
    a, z = [ts(x.strip()) for x in p[1].split("-->")]
    txt = " ".join(p[2:]).strip().replace("’", "'")
    f = FALADA.match(txt)
    if f:
        # sem duracao no srt: a janela vai do comeco da linha anterior ao
        # comeco da seguinte, e o whisper diz onde ela cai de fato
        linhas.append({"s": a, "e": a, "sec": "", "who": "Robot", "txt": f.group(1),
                       "solta": True})
        continue
    if txt.startswith("["):
        nome = re.split(r"\s+–\s+|[.,]", txt.strip("[]"))[0].strip()
        if nome in SECOES:
            sec = SECOES[nome]
        continue
    if txt in NUAS:
        sec = SECOES[{"Pre-Chorus": "Pre-Chorus"}.get(txt, txt)] if txt in SECOES else txt
        continue
    quem = ""
    m = QUEM.match(txt)
    if m:
        quem, txt = m.group(1), txt[m.end():]
    sec = sec or ABRE.get(txt, "")
    linhas.append({"s": a, "e": z, "sec": sec, "who": quem, "txt": txt})
    sec = ""

# a janela das falas soltas
for i, l in enumerate(linhas):
    if l.get("solta"):
        l["s"] = linhas[i - 1]["s"] if i else 0
        l["e"] = linhas[i + 1]["s"] if i + 1 < len(linhas) else l["e"] + 5

# ---- casar palavras ------------------------------------------------------
whi = json.load(open(WHI))["words"]
wn = [norm(w[0]) for w in whi]
todas = []  # (linha, indice na linha, palavra)
for i, l in enumerate(linhas):
    for j, w in enumerate(l["txt"].split()):
        todas.append((i, j, w))
ln = [norm(w) for _, _, w in todas]

par = {}
sm = difflib.SequenceMatcher(None, ln, wn, autojunk=False)
for blk in sm.get_matching_blocks():
    for k in range(blk.size):
        par[blk.a + k] = blk.b + k

for l in linhas:
    l["w"] = []
casadas = 0
for k, (i, j, w) in enumerate(todas):
    l = linhas[i]
    t = None
    if k in par:
        s0, e0 = whi[par[k]][1], whi[par[k]][2]
        # depois de uma pausa o whisper puxa o comeco da palavra para tras
        # e ela fica com mais de um segundo ("Here" 180.28-181.46). Palavra
        # cantada longa assim e rara: o comeco real fica perto do fim.
        if e0 - s0 > 0.7:
            s0 = e0 - 0.45
        if l["s"] - 0.6 <= s0 <= l["e"] + 0.3:
            t = [max(s0, l["s"]), min(max(e0, s0 + 0.08), l["e"] + 0.3)]
            casadas += 1
    l["w"].append([w, t])

# ---- interpolar o que ficou sem par -----------------------------------
for l in linhas:
    ws = l["w"]
    n = len(ws)
    # ancoras: comeco e fim da linha mais as casadas, em ordem
    idx = [k for k in range(n) if ws[k][1]]
    # garante monotonia: descarta casada que volta no tempo
    ok, ult = [], -1
    for k in idx:
        if ws[k][1][0] >= ult:
            ok.append(k); ult = ws[k][1][0]
        else:
            ws[k][1] = None
    pontos = [(-1, l["s"])] + [(k, ws[k][1][0]) for k in ok] + [(n, l["e"])]
    for (ka, ta), (kb, tb) in zip(pontos, pontos[1:]):
        vaos = kb - ka - 1
        if vaos <= 0:
            continue
        # quando a ancora da esquerda e uma palavra, o vao comeca no fim dela
        if ka >= 0:
            ta = ws[ka][1][1]
        passo = max(0.0, tb - ta) / (vaos + (1 if kb < n else 0) or 1)
        for v in range(vaos):
            k = ka + 1 + v
            ws[k][1] = [ta + passo * v, ta + passo * (v + 1)]
    l["w"] = [[w, round(t[0], 2), round(t[1], 2)] for w, t in ws]
    if l.pop("solta", False):
        l["s"], l["e"] = l["w"][0][1], l["w"][-1][2]
    l["s"], l["e"] = round(l["s"], 2), round(l["e"], 2)
    del l["txt"]

# ---- a onda ------------------------------------------------------------
with wave.open(WAV) as f:
    a = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(float)
    dur = f.getnframes() / f.getframerate()
pedacos = np.array_split(a, 120)
rms = np.array([np.sqrt(np.mean(p ** 2)) for p in pedacos])
onda = [max(8, int(round(100 * r / rms.max()))) for r in rms]

json.dump({"dur": round(dur, 2), "onda": onda, "linhas": linhas},
          open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print(f"{len(linhas)} linhas, {len(todas)} palavras, {casadas} casadas com o whisper")
