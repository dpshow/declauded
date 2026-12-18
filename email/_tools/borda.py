"""Coisas que as fatias estaticas (fatias.py) e o GIF (gif.py) dividem.

FUNDO e a cor em volta da coluna do e-mail. A arte tem vinheta: o miolo e
mais claro que a borda, e o claro varia de linha para linha. Sem isto a
coluna aparecia como uma caixa. Esfumando as laterais de cada fatia para
FUNDO, a borda de toda fatia casa com o fundo e a caixa some.
"""
import numpy as np

FUNDO = (62, 2, 10)          # #3e020a
ESFUMA = 0.07                # fracao da largura, de cada lado


def esfuma(rgb):
    """rgb: array HxWx3 (uint8, RGB). Devolve uma copia com as laterais em FUNDO."""
    h, w, _ = rgb.shape
    m = max(1, int(round(w * ESFUMA)))
    x = np.arange(w, dtype=float)
    t = np.clip(np.minimum(x, w - 1 - x) / m, 0, 1)
    t = t * t * (3 - 2 * t)                       # smoothstep
    f = np.array(FUNDO, float)
    out = rgb.astype(float) * t[None, :, None] + f * (1 - t[None, :, None])
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)
