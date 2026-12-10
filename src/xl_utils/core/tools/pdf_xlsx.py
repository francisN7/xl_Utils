"""Converter PDF para XLSX: o documento inteiro, página a página.

Entrada: caminho de PDF (textual, escaneado ou misto) ou imagem (TIFF
multipágina inclusive). Saída: ``PageResult`` por página, com a tabela dela.
Página com camada de texto é lida direto; sem texto, ou com uma imagem
grande e nenhuma tabela no texto, passa pelo OCR.
Erros: ``OcrError`` quando o arquivo não abre ou o motor não inicia.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_raw
from PIL import Image
from tesserocr import PyTessBaseAPI

from xl_utils.core.mime import PDF_SUFFIX
from xl_utils.core.ocr import OcrError, image_frames
from xl_utils.core.table.layout import PageTable
from xl_utils.core.table.page import DEFAULT_SCALE, table_from_image, table_from_words
from xl_utils.core.table.words import open_word_engine, pdf_words

# Escalas do spike: texto a 150 dpi (só para achar a grade), OCR a 200 dpi.
TEXT_SCALE = 150 / 72
OCR_DPI = 200
# Imagem que cobre ao menos 1/4 da página pode ser a tabela; logotipo não.
IMAGE_AREA = 0.25
# Palavra mais baixa que isto (px) é fonte pequena: o OCR repete ampliando mais.
# Medido: ampliar 4× só ajuda até ~10,5 px; de 12,5 px para cima empata ou piora.
SMALL_WORD_PX = 12.0
SMALL_SCALE = 4.0

Source = Literal["texto", "ocr"]


@dataclass(frozen=True, slots=True)
class PageResult:
    """Uma página lida; ``number`` começa em 1.

    ``table`` é ``None`` quando a página não tem nenhuma palavra. ``height`` é
    a altura da página em pixels, na mesma escala das coordenadas da tabela.
    """

    number: int
    table: PageTable | None
    height: float
    source: Source


class _Engine:
    """Motor de OCR do arquivo, aberto só na primeira página que precisar."""

    def __init__(self) -> None:
        self._api: PyTessBaseAPI | None = None

    def get(self) -> PyTessBaseAPI:
        if self._api is None:
            self._api = open_word_engine()
        return self._api

    def close(self) -> None:
        if self._api is not None:
            self._api.End()
            self._api = None


def iter_page_tables(path: Path) -> Iterator[PageResult]:
    """Lê as páginas na ordem, uma em memória por vez (dá para cancelar entre elas)."""
    engine = _Engine()
    try:
        if path.suffix.lower() == PDF_SUFFIX:
            yield from _pdf_pages(path, engine)
        else:
            yield from _image_pages(path, engine)
    finally:
        engine.close()


def _image_pages(path: Path, engine: _Engine) -> Iterator[PageResult]:
    frames = image_frames(path)
    try:
        for number, image in enumerate(frames, start=1):
            try:
                yield _ocr_page(number, image, engine)
            finally:
                image.close()
    finally:
        frames.close()


def _pdf_pages(path: Path, engine: _Engine) -> Iterator[PageResult]:
    try:
        document = pdfium.PdfDocument(path)
    except pdfium.PdfiumError as error:
        raise OcrError(
            f"Não foi possível abrir o PDF {path.name}: {error}. "
            "Confira se o arquivo não está corrompido ou protegido por senha."
        ) from error
    try:
        for index in range(len(document)):
            page = document[index]
            try:
                result = _pdf_page(index + 1, page, engine)
            finally:
                page.close()
            yield result
    finally:
        document.close()


def _pdf_page(number: int, page: pdfium.PdfPage, engine: _Engine) -> PageResult:
    words = pdf_words(page, TEXT_SCALE)
    if words:
        with _render(page, TEXT_SCALE) as image:
            table = table_from_words(image, words)
            result = PageResult(number, table, image.height, "texto")
        # A grade de uma tabela escaneada aparece no render, com células vazias.
        filled = table is not None and any(any(row) for row in table.rows)
        if filled or not _has_large_image(page):
            return result
    with _render(page, OCR_DPI / 72) as image:
        return _ocr_page(number, image, engine)


def _render(page: pdfium.PdfPage, scale: float) -> Image.Image:
    # O stub do pdfium tipa ``scale`` como int; em runtime aceita float.
    bitmap = page.render(scale=scale)  # pyright: ignore[reportArgumentType]
    return bitmap.to_pil().convert("L")


def _has_large_image(page: pdfium.PdfPage) -> bool:
    width, height = page.get_size()
    for item in page.get_objects(filter=[pdfium_raw.FPDF_PAGEOBJ_IMAGE]):
        left, bottom, right, top = item.get_bounds()
        if (right - left) * (top - bottom) >= IMAGE_AREA * width * height:
            return True
    return False


def _ocr_page(number: int, image: Image.Image, engine: _Engine) -> PageResult:
    table = table_from_image(image, engine.get(), scale=DEFAULT_SCALE)
    if table is not None and table.word_height < SMALL_WORD_PX:
        table = table_from_image(image, engine.get(), scale=SMALL_SCALE) or table
    return PageResult(number, table, image.height, "ocr")
