"""Imagem da página: endireitar, achar as linhas da grade e apagá-las.

É o único módulo da tabela que usa numpy sobre pixels. As posições voltam em
pixels da imagem recebida.
"""

import numpy as np
from PIL import Image

# Inclinação procurada (graus), passo da busca e ângulo abaixo do qual nada gira.
DESKEW_SPAN = 3.0
DESKEW_STEP = 0.25
DESKEW_MIN = 0.2
_DESKEW_SIDE = 800  # lado maior da miniatura usada na busca
_INK = 235  # abaixo disto o pixel conta como tinta no deskew
# Papel acinzentado (escaneado, foto): abaixo de _WHITE_PAPER o limiar desce
# até ficar _PAPER_MARGIN abaixo do fundo; em papel branco ele não muda.
_WHITE_PAPER = 245
_PAPER_MARGIN = 15
# Linha de grade: pixel escuro (< 240); horizontal cobre 70% da largura,
# vertical 75% da faixa entre a primeira e a última horizontal.
DARK = 240
HORIZONTAL_COVER = 0.7
VERTICAL_COVER = 0.75
MERGE_GAP = 8  # linhas a menos de 8 px viram uma só
_THICK = 4  # faixa mais grossa que isto (cinza do Excel) conta pela borda interna
# Sobra de linha além da vertical de fora só é coluna se tiver pelo menos esta
# fração da largura mediana das colunas; menos que isso é rebarba da borda.
_OPEN_COLUMN = 0.5
ERASE_MARGIN = 2


def deskew(
    image: Image.Image,
    span: float = DESKEW_SPAN,
    step: float = DESKEW_STEP,
) -> tuple[Image.Image, float]:
    """Gira a imagem até as linhas de texto ficarem retas; devolve também o ângulo."""
    small = image.convert("L")
    factor = _DESKEW_SIDE / max(small.size)
    small = small.resize((round(small.width * factor), round(small.height * factor)))
    best, best_angle = -1.0, 0.0
    limit = _ink_limit(np.asarray(small), _INK)
    for angle in np.arange(-span, span + 1e-9, step):
        rotated = small.rotate(
            float(angle), fillcolor=255, resample=Image.Resampling.BILINEAR
        )
        mask = np.asarray(rotated) < limit
        score = float(np.square(mask.sum(axis=1)).sum())
        if score > best:
            best, best_angle = score, float(angle)
    if abs(best_angle) < DESKEW_MIN:
        return image, 0.0
    fill = "white" if image.mode != "L" else 255
    rotated = image.rotate(
        best_angle, expand=False, fillcolor=fill, resample=Image.Resampling.BICUBIC
    )
    return rotated, best_angle


def _ink_limit(pixels: np.ndarray, limit: int) -> float:
    """Valor abaixo do qual o pixel é tinta; o papel é a mediana da página."""
    paper = float(np.median(pixels))
    return limit if paper >= _WHITE_PAPER else min(limit, paper - _PAPER_MARGIN)


def _runs(flags: np.ndarray, merge_gap: int) -> list[float]:
    """Posição de cada linha: centro da sequência; borda interna se for faixa grossa."""
    spans: list[list[int]] = []
    start: int | None = None
    for i, flag in enumerate(flags):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            spans.append([start, i - 1])
            start = None
    if start is not None:
        spans.append([start, len(flags) - 1])
    merged: list[list[int]] = []
    for a, b in spans:
        if merged and a - merged[-1][1] <= merge_gap:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    out: list[float] = []
    for k, (a, b) in enumerate(merged):
        if b - a + 1 > _THICK and k == 0:
            out.append(float(b))  # faixa cinza no começo (letras do Excel)
        elif b - a + 1 > _THICK and k == len(merged) - 1:
            out.append(float(a))
        else:
            out.append((a + b) / 2)
    return out


def grid_lines(image: Image.Image) -> tuple[list[float], list[float]]:
    """Posições y das horizontais e x das verticais; vazias sem grade."""
    gray = np.asarray(image.convert("L"))
    mask = gray < _ink_limit(gray, DARK)
    width = mask.shape[1]
    ys = _runs(mask.sum(axis=1) >= HORIZONTAL_COVER * width, MERGE_GAP)
    if len(ys) < 2:
        return [], []
    band = mask[int(ys[0]) : int(ys[-1]) + 1]
    xs = _runs(band.sum(axis=0) >= VERTICAL_COVER * band.shape[0], MERGE_GAP)
    return ys, xs


def _reach(covered: np.ndarray, start: int, step: int) -> float:
    """Até onde a tinta segue sem interrupção a partir de ``start``."""
    last, i = start, start + step
    while 0 <= i < covered.size and abs(i - last) <= MERGE_GAP:
        if covered[i]:
            last = i
        i += step
    return float(last)


def line_span(
    image: Image.Image, ys: list[float], xs: list[float]
) -> tuple[float, float] | None:
    """Limites da tabela pelas horizontais; ``None`` sem grade.

    Vai além da primeira ou da última vertical quando as horizontais seguem o
    bastante para haver uma coluna sem a borda de fora; senão, fica nelas.
    Traço solto longe da tabela (borda do scanner, moldura) não conta.
    """
    if len(ys) < 2 or len(xs) < 2:
        return None
    gray = np.asarray(image.convert("L"))
    mask = gray < _ink_limit(gray, DARK)
    # Cada linha vale pela faixa em volta dela: a posição é o centro.
    lines = [mask[max(int(y) - 2, 0) : int(y) + 3].any(axis=0) for y in ys]
    covered = np.mean(lines, axis=0) >= HORIZONTAL_COVER
    start = _reach(covered, int(xs[0]), -1)
    end = _reach(covered, int(xs[-1]), 1)
    shortest = _OPEN_COLUMN * float(np.median(np.diff(xs)))
    if xs[0] - start < shortest:
        start = xs[0]
    if end - xs[-1] < shortest:
        end = xs[-1]
    return start, end


def erase_lines(
    image: Image.Image,
    ys: list[float],
    xs: list[float],
    span: tuple[float, float] | None = None,
    margin: int = ERASE_MARGIN,
) -> Image.Image:
    """Apaga as linhas de grade; o OCR de bloco se perde com elas.

    ``span`` estende o apagamento das horizontais além das verticais de fora.
    """
    if len(ys) < 2 or len(xs) < 2:
        return image
    pixels = np.asarray(image.convert("RGB")).copy()
    top, bottom = max(int(ys[0]) - margin, 0), int(ys[-1]) + margin + 1
    left, right = max(int(xs[0]) - margin, 0), int(xs[-1]) + margin + 1
    start, end = left, right
    if span is not None:
        start, end = min(left, int(span[0])), max(right, int(span[1]) + 1)
    for y in ys:
        pixels[max(int(y) - margin, 0) : int(y) + margin + 1, start:end] = 255
    for x in xs:
        pixels[top:bottom, max(int(x) - margin, 0) : int(x) + margin + 1] = 255
    return Image.fromarray(pixels)
