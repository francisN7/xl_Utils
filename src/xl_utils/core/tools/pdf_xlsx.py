"""Converter PDF para XLSX: o documento inteiro, página a página.

Entrada: caminho de PDF (textual, escaneado ou misto) ou imagem (TIFF
multipágina inclusive). ``iter_page_tables`` dá uma página por vez e o
``PdfTableCollector`` junta tudo em duas tabelas de ``str``: a reconstruída
(páginas emendadas, sem o cabeçalho repetido) e a ``TEXTO``, com o que sobrou
fora dela. ``pdf_to_tables`` faz as duas coisas de uma vez.
Página com camada de texto é lida direto; sem texto, ou com uma imagem
grande e nenhuma tabela no texto, passa pelo OCR.
Erros: ``OcrError`` quando o arquivo não abre ou o motor não inicia.
"""

import contextlib
import re
from collections.abc import Generator, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import pandas as pd
import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_raw
from PIL import Image
from tesserocr import PyTessBaseAPI

from xl_utils.core.mime import PDF_SUFFIX
from xl_utils.core.ocr import OcrError, image_frames
from xl_utils.core.pdf import clean_text, pdf_page_count
from xl_utils.core.table.layout import OutsideLine, PageTable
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

# Linha fora da tabela abaixo desta fração da altura é rodapé.
FOOTER_FROM = 0.92
_PAGE_NUMBER = re.compile(r"(p[aá]g(ina)?\.?\s*)?\d+(\s*(de|/)\s*\d+)?", re.I)
TEXT_COLUMNS = ["TEXTO", "PÁGINA", "TIPO PRESUMIDO"]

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


def iter_page_tables(path: Path, suffix: str | None = None) -> Generator[PageResult]:
    """Lê as páginas na ordem, uma em memória por vez (dá para cancelar entre elas).

    ``suffix`` é o tipo real do arquivo; sem ele, vale a extensão do nome.
    """
    engine = _Engine()
    try:
        if _is_pdf(path, suffix):
            yield from _pdf_pages(path, engine)
        else:
            yield from _image_pages(path, engine)
    finally:
        engine.close()


def page_count(path: Path, suffix: str | None = None) -> int:
    """Conta as páginas sem ler nenhuma (em imagem, os quadros).

    Erros: ``PdfReadError`` no PDF e ``OcrError`` na imagem que não abre.
    """
    if _is_pdf(path, suffix):
        return pdf_page_count(path)
    try:
        with Image.open(path) as image:
            return getattr(image, "n_frames", 1)
    except (OSError, Image.DecompressionBombError) as error:
        raise OcrError(
            f"Não foi possível abrir a imagem {path.name}: {error}."
        ) from error


def _is_pdf(path: Path, suffix: str | None) -> bool:
    return (suffix or path.suffix).lower() == PDF_SUFFIX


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
            try:
                page = document[index]
                try:
                    result = _pdf_page(index + 1, page, engine)
                finally:
                    page.close()
            except pdfium.PdfiumError as error:
                raise OcrError(
                    f"Não foi possível ler a página {index + 1} de {path.name}: "
                    f"{error}. Confira se o arquivo não está corrompido."
                ) from error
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
    api = engine.get()
    try:
        table = table_from_image(image, api, scale=DEFAULT_SCALE)
    except OcrError as error:
        raise OcrError(f"O OCR falhou na página {number}. {error}") from error
    if table is not None and table.word_height < SMALL_WORD_PX:
        # A releitura ampliada é melhoria: se falhar, vale a primeira.
        with contextlib.suppress(OcrError):
            table = table_from_image(image, api, scale=SMALL_SCALE) or table
    return PageResult(number, table, image.height, "ocr")


def _row_key(row: list[str]) -> list[str]:
    """Linha para comparar cabeçalhos: sem caixa, espaços extras e vazios no fim."""
    key = [" ".join(cell.split()).casefold() for cell in row]
    while key and not key[-1]:
        key.pop()
    return key


def _column_names(header: list[str]) -> list[str]:
    """Nomes únicos: vazio vira ``COLUNA N``; repetido ganha ``(2)``, ``(3)``…"""
    names: list[str] = []
    for position, cell in enumerate(header, start=1):
        base = clean_text(cell).strip() or f"COLUNA {position}"
        name, copy = base, 1
        while name in names:
            copy += 1
            name = f"{base} ({copy})"
        names.append(name)
    return names


def _presumed_type(line: OutsideLine, top: float, height: float) -> str:
    if _PAGE_NUMBER.fullmatch(line.text.strip()):
        return "numeração de página"
    if line.cy < top:
        return "título"
    return "rodapé" if line.cy > FOOTER_FROM * height else "nota"


@dataclass(slots=True)
class PdfTableCollector:
    """Junta as páginas de um documento, na ordem em que chegam.

    O controller alimenta uma página por vez (com progresso e cancelamento
    entre elas). O cabeçalho é a primeira linha da primeira tabela; nas
    páginas seguintes ele só sai quando volta como primeira linha.
    """

    total_pages: int = 0
    ocr_pages: int = 0
    empty_pages: list[int] = field(default_factory=list)
    _rows: list[list[str]] = field(default_factory=list)
    _text: list[tuple[str, str, str]] = field(default_factory=list)

    def add(self, result: PageResult) -> None:
        """Registra uma página lida."""
        self.total_pages += 1
        if result.source == "ocr":
            self.ocr_pages += 1
        table = result.table
        if table is None:
            self.empty_pages.append(result.number)
            return
        for line in table.outside:
            kind = _presumed_type(line, table.top, result.height)
            self._text.append((clean_text(line.text), str(result.number), kind))
        # Grade desenhada sem nada escrito não é tabela.
        if not any(any(row) for row in table.rows):
            return
        rows = table.rows
        if self._rows and _row_key(rows[0]) == _row_key(self._rows[0]):
            rows = rows[1:]
        self._rows.extend(rows)

    def table_frame(self) -> pd.DataFrame:
        """A tabela emendada; linhas curtas são completadas com ``""``."""
        if not self._rows:
            return pd.DataFrame()
        width = max(len(row) for row in self._rows)
        header, *body = [row + [""] * (width - len(row)) for row in self._rows]
        data = [[clean_text(cell) for cell in row] for row in body]
        return pd.DataFrame(data, columns=_column_names(header), dtype=str)

    def text_frame(self) -> pd.DataFrame:
        """O texto fora das tabelas, com a página e o tipo presumido."""
        return pd.DataFrame(self._text, columns=TEXT_COLUMNS, dtype=str)


def pdf_to_tables(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Atalho puro: o documento inteiro em (tabela, texto fora dela)."""
    collector = PdfTableCollector()
    for result in iter_page_tables(path):
        collector.add(result)
    return collector.table_frame(), collector.text_frame()
