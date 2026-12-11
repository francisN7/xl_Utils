"""Reconstrução de tabela a partir de palavras: modo grade e modo posição.

Grade: as linhas desenhadas já vêm detectadas (``ys``, ``xs``) e cada palavra
cai na célula que contém o seu centro. Posição: sem linhas, as calhas de x
vazias separam as colunas. Palavras fora da tabela viram ``OutsideLine``
(título, nota, rodapé), que a classificação do documento usa depois.
"""

import re
from dataclasses import dataclass, field
from statistics import median
from typing import Literal

import numpy as np

from xl_utils.core.table.words import Word

# Tolerância vertical de uma linha física, em alturas de palavra (mediana).
LINE_TOLERANCE = 0.6
# Palavra a menos de 0,8 altura da borda da célula foi quebrada no meio.
EDGE_TOUCH = 0.8
# Calha de x: coberta em até 40% das linhas e larga ao menos 0,8 altura (mín. 6 px).
GUTTER_COVER = 0.4
GUTTER_MIN_WIDTH = 0.8
GUTTER_MIN_PX = 6
# Linha de dados: preenche ao menos metade das colunas (mín. 2).
BODY_FILL = 0.5
# Faixa do Excel: 60% das letras / 70% dos números de linha.
EXCEL_LETTERS = 0.6
EXCEL_NUMBERS = 0.7
# Continuação após a última linha cheia: 1ª coluna vazia, a até 1,8 altura acima.
CONTINUATION_GAP = 1.8

_STRAY = "|—–_ "

Mode = Literal["grade", "posicao"]


@dataclass(frozen=True, slots=True)
class OutsideLine:
    """Linha de texto fora da tabela; ``cy`` e ``h`` em pixels da página."""

    text: str
    cy: float
    h: float


@dataclass(slots=True)
class PageTable:
    """Tabela de uma página, com o que sobrou fora dela."""

    rows: list[list[str]]
    outside: list[OutsideLine] = field(default_factory=list)
    top: float = 0.0
    bottom: float = 0.0
    mode: Mode = "grade"
    # Altura mediana das palavras, em pixels da imagem recebida.
    word_height: float = 0.0


def cluster_lines(words: list[Word]) -> list[list[Word]]:
    """Agrupa palavras em linhas físicas pela proximidade vertical do centro."""
    if not words:
        return []
    tolerance = LINE_TOLERANCE * median(w.h for w in words)
    lines: list[list[Word]] = []
    for word in sorted(words, key=lambda w: w.cy):
        if lines and abs(word.cy - median(x.cy for x in lines[-1])) <= tolerance:
            lines[-1].append(word)
        else:
            lines.append([word])
    return [sorted(line, key=lambda w: w.x0) for line in lines]


def join_cell(words: list[Word], x_right: float | None, height: float) -> str:
    """Junta as palavras de uma célula, linha a linha, com espaço.

    Sem espaço só quando a linha anterior tem UMA palavra encostada na borda
    direita (palavra quebrada no meio: ``PROCEDIMENT`` + ``O``); a
    continuação herda a caixa alta e perde parênteses de OCR. Traços soltos
    do OCR (``—``, ``|``) saem.
    """
    out = ""
    prev_count, prev_x1 = 0, 0.0
    for line in cluster_lines(words):
        kept = [(w.text.strip(_STRAY), w) for w in line]
        kept = [(text, w) for text, w in kept if text]
        if not kept:
            continue
        text = " ".join(t for t, _ in kept)
        if out:
            touching = (
                x_right is not None
                and prev_x1 > x_right - EDGE_TOUCH * height
                and prev_count == 1
            )
            if touching:
                fragment = text.strip("()[]{}")
                out += fragment.upper() if out[-1].isupper() else fragment
            else:
                out += " " + text
        else:
            out = text
        prev_count, prev_x1 = len(kept), kept[-1][1].x1
    return out.strip()


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _outside(words: list[Word]) -> list[OutsideLine]:
    return [
        OutsideLine(
            " ".join(w.text for w in line),
            median(w.cy for w in line),
            median(w.h for w in line),
        )
        for line in cluster_lines(words)
    ]


def text_only(words: list[Word]) -> PageTable:
    """Página sem tabela: todo o texto fica fora, para não se perder."""
    return PageTable([], _outside(words))


def implicit_bounds(
    lines: list[float],
    words: list[Word],
    axis: Literal["x", "y"],
    size: float,
    span: tuple[float, float] | None = None,
) -> list[float]:
    """Acrescenta o limite que falta quando há célula fora das linhas.

    ``span`` é onde as linhas do outro eixo começam e terminam: palavra além
    da última linha, mas ainda dentro dele, é uma coluna sem a borda de fora,
    de qualquer largura. Sem isso, vale a borda da imagem, e só se a folga até
    ela cabe numa célula média.
    """
    if len(lines) < 2:
        return list(lines)
    avg = (lines[-1] - lines[0]) / (len(lines) - 1)

    def center(w: Word) -> float:
        return w.cx if axis == "x" else w.cy

    out = list(lines)
    start, end = span if span is not None else (out[0], out[-1])
    if any(start <= center(w) < out[0] for w in words):
        out.insert(0, start)
    elif any(center(w) < out[0] for w in words) and out[0] <= avg:
        out.insert(0, 0.0)
    if any(out[-1] < center(w) <= end for w in words):
        out.append(end + 1)
    elif any(center(w) > out[-1] for w in words) and size - out[-1] <= avg:
        out.append(float(size))
    return out


def grid_table(ys: list[float], xs: list[float], words: list[Word]) -> PageTable | None:
    """Tabela pelas linhas desenhadas; ``None`` com menos de uma célula."""
    if len(ys) < 2 or len(xs) < 2:
        return None
    height = median(w.h for w in words) if words else 10.0
    rows: list[list[str]] = []
    used: set[int] = set()
    for r in range(len(ys) - 1):
        row: list[str] = []
        for c in range(len(xs) - 1):
            inside = [
                w
                for w in words
                if xs[c] <= w.cx < xs[c + 1] and ys[r] <= w.cy < ys[r + 1]
            ]
            used.update(id(w) for w in inside)
            row.append(_clean(join_cell(inside, xs[c + 1], height)) if inside else "")
        rows.append(row)
    rest = [w for w in words if id(w) not in used]
    return PageTable(drop_excel_band(rows), _outside(rest), ys[0], ys[-1], "grade")


def drop_excel_band(rows: list[list[str]]) -> list[list[str]]:
    """Tira a faixa de letras (A, B, C…) e a coluna de números de linha do Excel."""
    if len(rows) > 2 and rows[0]:
        cells = [c for c in rows[0][1:] if c]
        letters = sum(bool(re.fullmatch(r"[A-Z]{1,2}", c)) for c in cells)
        if cells and letters >= EXCEL_LETTERS * len(cells):
            rows = rows[1:]
    if rows and len(rows[0]) > 2:
        col = [r[0] for r in rows[1:] if r[0]]
        numbers = sum(bool(re.fullmatch(r"\d+", c)) for c in col)
        mostly = not rows[0][0].strip() and numbers >= EXCEL_NUMBERS * len(col)
        if col and (mostly or numbers == len(col)):
            rows = [r[1:] for r in rows]
    return rows


def _gutters(
    cover: np.ndarray, limit: float, min_width: float
) -> list[tuple[int, int]]:
    """Trechos de cobertura até ``limit`` e largura mínima, longe das pontas."""
    free = cover <= limit
    spans: list[tuple[int, int]] = []
    start: int | None = None
    for i, flag in enumerate(free):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            spans.append((start, i - 1))
            start = None
    if start is not None:
        spans.append((start, len(free) - 1))
    return [
        (a, b)
        for a, b in spans
        if b - a + 1 >= min_width and a > 0 and b < len(free) - 1
    ]


def position_table(words: list[Word]) -> PageTable | None:
    """Tabela sem linhas desenhadas, pelas calhas de x; ``None`` se não achar."""
    lines = cluster_lines(words)
    if len(lines) < 2:
        return None
    height = median(w.h for w in words)
    x_min = min(w.x0 for w in words)
    x_max = max(w.x1 for w in words)
    width = int(x_max - x_min) + 2
    cover = np.zeros(width)
    for line in lines:
        mark = np.zeros(width, dtype=bool)
        for w in line:
            mark[int(w.x0 - x_min) : int(w.x1 - x_min) + 1] = True
        cover += mark
    spans = _gutters(
        cover, GUTTER_COVER * len(lines), max(GUTTER_MIN_WIDTH * height, GUTTER_MIN_PX)
    )
    seps = [x_min + (a + b) / 2 for a, b in spans]
    ncols = len(seps) + 1

    def col_of(w: Word) -> int:
        return sum(w.cx > s for s in seps)

    need = max(2, int(BODY_FILL * ncols))
    filled = [
        i for i, line in enumerate(lines) if len({col_of(w) for w in line}) >= need
    ]
    if not filled:
        return None
    first, last = filled[0], filled[-1]
    while last + 1 < len(
        lines
    ):  # continuação da última linha, que preenche só uma coluna
        nxt, prev = lines[last + 1], lines[last]
        gap = median(w.cy for w in nxt) - median(w.cy for w in prev)
        if any(col_of(w) == 0 for w in nxt) or gap > CONTINUATION_GAP * height:
            break
        last += 1
    rows: list[list[list[Word]]] = []
    for line in lines[first : last + 1]:
        cells: list[list[Word]] = [[] for _ in range(ncols)]
        for w in line:
            cells[col_of(w)].append(w)
        if rows and not cells[0] and any(cells):  # continuação: 1ª coluna vazia
            for i, cell in enumerate(cells):
                rows[-1][i].extend(cell)
        else:
            rows.append(cells)
    edges = [x_min, *seps, x_max]
    grid = [
        [_clean(join_cell(cell, edges[i + 1], height)) for i, cell in enumerate(row)]
        for row in rows
    ]
    rest = [w for i, line in enumerate(lines) if not first <= i <= last for w in line]
    return PageTable(
        drop_excel_band(grid),
        _outside(rest),
        lines[first][0].y0,
        lines[last][-1].y1,
        "posicao",
    )
