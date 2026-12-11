"""Palavras com caixa: da camada de texto do PDF e do OCR.

As coordenadas ficam em pixels da página renderizada (``pt * scale``), com y
crescendo para baixo, para casar com a imagem da grade.
"""

from dataclasses import dataclass

import pypdfium2 as pdfium
import tesserocr
from PIL import Image
from tesserocr import PSM, RIL, PyTessBaseAPI

from xl_utils.core.ocr import LANGUAGE, OcrError, tessdata_dir

# Vão entre caracteres, em alturas de caractere, que separa duas palavras.
_GAP_RATIO = 0.6
_IGNORED_CHARS = "\x02\x03"


@dataclass(frozen=True, slots=True)
class Word:
    """Palavra com a caixa que ocupa na página."""

    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    conf: float = 100.0

    @property
    def cx(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def cy(self) -> float:
        return (self.y0 + self.y1) / 2

    @property
    def h(self) -> float:
        return self.y1 - self.y0


Box = tuple[float, float, float, float]  # esquerda, base, direita, topo (pontos)


def pdf_words(page: pdfium.PdfPage, scale: float) -> list[Word]:
    """Palavras da camada de texto; y de cima para baixo, em ``pt * scale``."""
    text_page = page.get_textpage()
    height = page.get_height()
    words: list[Word] = []
    current: list[tuple[str, Box]] = []

    def flush() -> None:
        if not current:
            return
        boxes = [box for _, box in current]
        words.append(
            Word(
                min(b[0] for b in boxes) * scale,
                (height - max(b[3] for b in boxes)) * scale,
                max(b[2] for b in boxes) * scale,
                (height - min(b[1] for b in boxes)) * scale,
                "".join(char for char, _ in current),
            )
        )
        current.clear()

    try:
        for index in range(text_page.count_chars()):
            char = text_page.get_text_range(index, 1)
            if not char or char.isspace() or char in _IGNORED_CHARS:
                flush()
                continue
            box: Box = text_page.get_charbox(index)
            if current:
                previous = current[-1][1]
                tall = max(max(b[3] - b[1] for _, b in current), box[3] - box[1])
                if (
                    box[0] - previous[2] > _GAP_RATIO * tall
                    or box[0] < previous[0] - tall
                ):
                    flush()
            current.append((char, box))
        flush()
    finally:
        text_page.close()
    return words


def open_word_engine() -> PyTessBaseAPI:
    """Abre o Tesseract para palavras de uma tabela (bloco único).

    Quem chama fecha (``with``); abrir o ``por.traineddata`` custa ~1 s,
    então o certo é um motor por arquivo.
    """
    try:
        return tesserocr.PyTessBaseAPI(
            path=str(tessdata_dir()), lang=LANGUAGE, psm=PSM.SINGLE_BLOCK
        )
    except RuntimeError as error:
        raise OcrError(f"Não foi possível iniciar o OCR: {error}.") from error


def ocr_words(api: PyTessBaseAPI, image: Image.Image, scale: float = 1.0) -> list[Word]:
    """Palavras do OCR; as caixas voltam para a escala da imagem recebida.

    Erros: ``OcrError`` quando o motor falha ao ler a imagem.
    """
    gray = image.convert("L")
    if scale != 1.0:
        size = (round(gray.width * scale), round(gray.height * scale))
        gray = gray.resize(size, Image.Resampling.LANCZOS)
    try:
        api.SetImage(gray)
        api.Recognize()
        iterator = api.GetIterator()
    except RuntimeError as error:
        raise OcrError(f"O motor não conseguiu ler a imagem: {error}.") from error
    words: list[Word] = []
    if iterator is None:
        return words
    while True:
        try:
            text = iterator.GetUTF8Text(RIL.WORD)
        except RuntimeError:  # página sem nada legível: o iterador vem vazio
            text = ""
        box = iterator.BoundingBox(RIL.WORD)
        if text and text.strip() and box:
            left, top, right, bottom = box
            words.append(
                Word(
                    left / scale,
                    top / scale,
                    right / scale,
                    bottom / scale,
                    text.strip(),
                    iterator.Confidence(RIL.WORD),
                )
            )
        if not iterator.Next(RIL.WORD):
            break
    return words
