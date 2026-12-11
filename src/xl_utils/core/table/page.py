"""Uma página vira tabela: imagem escaneada (OCR) ou PDF com texto."""

from statistics import median

from PIL import Image
from tesserocr import PyTessBaseAPI

from xl_utils.core.table.image import deskew, erase_lines, grid_lines, line_span
from xl_utils.core.table.layout import (
    PageTable,
    grid_table,
    implicit_bounds,
    position_table,
    text_only,
)
from xl_utils.core.table.words import Word, ocr_words

DEFAULT_SCALE = 2.0


def _with_grid(image: Image.Image, words: list[Word]) -> PageTable | None:
    ys, xs = grid_lines(image)
    if len(ys) < 2 or len(xs) < 2:
        return None
    span = line_span(image, ys, xs)
    ys = implicit_bounds(ys, words, "y", image.height)
    xs = implicit_bounds(xs, words, "x", image.width, span)
    return grid_table(ys, xs, words)


def _build(image: Image.Image, words: list[Word]) -> PageTable | None:
    """Grade, senão posição, senão só texto; ``None`` sem nenhuma palavra."""
    if not words:
        return None
    table = _with_grid(image, words) or position_table(words) or text_only(words)
    table.word_height = median(w.h for w in words)
    return table


def table_from_image(
    image: Image.Image, api: PyTessBaseAPI, *, scale: float = DEFAULT_SCALE
) -> PageTable | None:
    """Tabela de uma imagem: endireita, apaga a grade, lê palavras e monta.

    Grade achada na imagem como veio dispensa o giro: em página com pouco
    texto o ``deskew`` pode girar 0,25° o que já está reto e sumir com ela.

    Com linhas desenhadas usa a grade; sem elas, recua para a posição; sem
    tabela, devolve só o texto (``rows`` vazio).
    ``scale`` amplia a imagem só para o OCR (fonte pequena pede mais).
    """
    straight = image
    ys, xs = grid_lines(straight)
    if len(ys) < 2 or len(xs) < 2:
        straight, _ = deskew(image)
        ys, xs = grid_lines(straight)
    clean = erase_lines(straight, ys, xs, line_span(straight, ys, xs))
    return _build(straight, ocr_words(api, clean, scale))


def table_from_words(image: Image.Image, words: list[Word]) -> PageTable | None:
    """Tabela de um PDF com texto: a grade vem da página renderizada.

    ``image`` e ``words`` têm de estar na mesma escala (``pt * scale``).
    """
    return _build(image, words)
