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

# Versao 3 da musica (19/12): a Suno escreve cada rubrica numa linha propria,
# com tempo, e toda linha de letra tem a sua janela. Uma rubrica entre
# colchetes ou abre secao, ou diz quem fala a seguir, ou e efeito sonoro
# (fica de fora). Quem fala vale ate a proxima rubrica.
SECOES = {
    "Spoken dialogue": "Intro", "Verse 1": "Verse 1", "Pre-Chorus": "Pre-chorus",
    "Chorus": "Chorus", "Verse 2": "Verse 2", "Bridge": "Bridge",
    "Final Chorus": "Final chorus", "Music stops abruptly": "Encore",
}
QUEM = {
    "Santa": "Santa", "Elf": "Elf", "Crew": "Crew", "Entire crew": "Entire crew",
    "Robotic voice": "Robot", "Santa, spoken quietly": "Santa, quietly",
}
# Linhas cantadas que a Suno pos depois de um [Crew]: sao verso, nao fala,
# e abrem a secao dita aqui.
CANTO = {"We fixed all the fingers and Rudolph's red nose,": "Final verse"}


def ts(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower().replace("’", "'"))


blocos = open(SRT, encoding="utf-8").read().strip().split("\n\n")
linhas, sec, quem = [], "", ""
for b in blocos:
    p = b.split("\n")
    a, z = [ts(x.strip()) for x in p[1].split("-->")]
    txt = " ".join(p[2:]).strip().replace("’", "'")
    if txt.startswith("["):
        r = txt.strip("[]")
        nome = re.split(r"\s+–\s+", r)[0].strip()
        if nome in SECOES:
            sec, quem = SECOES[nome], ""
        else:
            # a chave mais longa que abre a rubrica ("Entire crew shouting");
            # efeito sonoro ou "Verse 1 continued" zera quem fala
            ks = [k for k in QUEM if r.startswith(k)]
            quem = QUEM[max(ks, key=len)] if ks else ""
        continue
    # a Suno escreve "Dee-Clauded" para cantar certo; na tela e DeClauded
    txt = txt.replace("Dee-Clauded", "DeClauded")
    if txt in CANTO:
        sec, quem = CANTO[txt], ""
    linhas.append({"s": a, "e": z, "sec": sec, "who": quem, "txt": txt})
    sec = ""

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
