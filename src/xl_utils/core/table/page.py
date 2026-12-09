"""Uma página vira tabela: imagem escaneada (OCR) ou PDF com texto."""

from PIL import Image
from tesserocr import PyTessBaseAPI

from xl_utils.core.table.image import deskew, erase_lines, grid_lines
from xl_utils.core.table.layout import (
    PageTable,
    grid_table,
    implicit_bounds,
    position_table,
)
from xl_utils.core.table.words import Word, ocr_words

DEFAULT_SCALE = 2.0


def _with_grid(image: Image.Image, words: list[Word]) -> PageTable | None:
    ys, xs = grid_lines(image)
    if len(ys) < 2 or len(xs) < 2:
        return None
    ys = implicit_bounds(ys, words, "y", image.height)
    xs = implicit_bounds(xs, words, "x", image.width)
    return grid_table(ys, xs, words)


def table_from_image(
    image: Image.Image, api: PyTessBaseAPI, *, scale: float = DEFAULT_SCALE
) -> PageTable | None:
    """Tabela de uma imagem: endireita, apaga a grade, lê palavras e monta.

    Com linhas desenhadas usa a grade; sem elas, recua para a posição.
    ``scale`` amplia a imagem só para o OCR (fonte pequena pede mais).
    """
    straight, _ = deskew(image)
    ys, xs = grid_lines(straight)
    clean = erase_lines(straight, ys, xs)
    words = ocr_words(api, clean, scale)
    if not words:
        return None
    return _with_grid(straight, words) or position_table(words)


def table_from_words(image: Image.Image, words: list[Word]) -> PageTable | None:
    """Tabela de um PDF com texto: a grade vem da página renderizada.

    ``image`` e ``words`` têm de estar na mesma escala (``pt * scale``).
    """
    if not words:
        return None
    return _with_grid(image, words) or position_table(words)
