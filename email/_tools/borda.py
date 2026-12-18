"""Coisas que as fatias estaticas (fatias.py) e o GIF (gif.py) dividem.

FUNDO e a cor em volta da coluna do e-mail. A arte tem vinheta: o fundo dela
e mais claro no miolo e o claro varia de linha para linha, entao a coluna
aparecia como uma faixa mais clara que o vinho de fora (Felipe, 18/12).

Esfumar so a borda nao bastava: sobrava um degrade visivel. Agora a vinheta
e APLAINADA nas laterais. Estima-se o fundo da arte (so os pixels de fundo,
sem os personagens) como um campo suave B(x, y), e desconta-se (B - FUNDO)
com peso 1 na borda e 0 a 40% para dentro. A borda de toda fatia cai
exatamente em FUNDO, e o brilho no miolo, atras da trupe, continua.
"""
import numpy as np
import cv2

FUNDO = (62, 2, 10)          # #3e020a
DENTRO = 0.40                # ate onde, da borda para dentro, o fundo e aplainado
ESFUMA = 0.02                # sobra um esfumado curtinho, por seguranca


def campo(arte):
    """arte: RGB HxWx3 uint8 (a arte inteira, 1080x1440).
    Devolve o desconto D (float HxWx3), a subtrair da arte."""
    a = arte.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    fundo = ((r < 115) & (g < 22) & (b < 32)).astype(np.float32)   # vinho liso
    fundo = cv2.erode(fundo, np.ones((5, 5), np.uint8))
    s = 45
    peso = cv2.GaussianBlur(fundo, (0, 0), s)
    B = np.stack([cv2.GaussianBlur(a[..., c] * fundo, (0, 0), s) for c in range(3)], -1)
    B = B / np.maximum(peso, 1e-3)[..., None]
    h, w, _ = a.shape
    x = np.arange(w, dtype=np.float32)
    t = np.clip(np.minimum(x, w - 1 - x) / (w * DENTRO), 0, 1)
    t = t * t * (3 - 2 * t)
    wgt = (1 - t)[None, :, None]
    return (B - np.array(FUNDO, np.float32)) * wgt


def aplana(rgb, D):
    """Subtrai o desconto (do mesmo tamanho) e esfuma o fio da borda."""
    out = rgb.astype(np.float32) - D
    return esfuma(np.clip(out + 0.5, 0, 255).astype(np.uint8))


def esfuma(rgb):
    h, w, _ = rgb.shape
    m = max(1, int(round(w * ESFUMA)))
    x = np.arange(w, dtype=float)
    t = np.clip(np.minimum(x, w - 1 - x) / m, 0, 1)
    t = t * t * (3 - 2 * t)
    f = np.array(FUNDO, float)
    out = rgb.astype(float) * t[None, :, None] + f * (1 - t[None, :, None])
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)
