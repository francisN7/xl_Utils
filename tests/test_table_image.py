"""Testes da tabela de uma página: imagens fictícias (OCR) e PDF textual."""

from collections.abc import Iterator
from pathlib import Path

import pypdfium2 as pdfium
import pytest
from pdf_helpers import write_pdf
from table_helpers import ROWS, draw_table
from tesserocr import PyTessBaseAPI

from xl_utils.core.table.image import deskew, grid_lines
from xl_utils.core.table.page import table_from_image
from xl_utils.core.table.words import open_word_engine, pdf_words


@pytest.fixture(scope="module")
def api() -> Iterator[PyTessBaseAPI]:
    with open_word_engine() as engine:
        yield engine


def _rows(image, api) -> list[list[str]]:
    table = table_from_image(image, api)
    assert table is not None
    return table.rows


def test_com_borda_usa_a_grade(api: PyTessBaseAPI) -> None:
    table = table_from_image(draw_table(ROWS, borders=True), api)
    assert table is not None
    assert table.mode == "grade"
    assert table.rows == ROWS
    assert 10 < table.word_height < 30  # fonte 22, na escala da imagem


def test_sem_borda_recua_para_a_posicao(api: PyTessBaseAPI) -> None:
    table = table_from_image(draw_table(ROWS, borders=False), api)
    assert table is not None
    assert table.mode == "posicao"
    assert table.rows == ROWS


def _multiline() -> list[list[str]]:
    rows = [list(row) for row in ROWS]
    rows[2][1] = "Campinas\nSao Paulo"
    return rows


def test_multilinha_com_borda_fica_numa_celula(api: PyTessBaseAPI) -> None:
    expected = [list(row) for row in ROWS]
    expected[2][1] = "Campinas Sao Paulo"
    assert _rows(draw_table(_multiline(), borders=True), api) == expected


def test_multilinha_sem_borda_fica_numa_celula_so(api: PyTessBaseAPI) -> None:
    expected = [list(row) for row in ROWS]
    expected[2][1] = "Campinas Sao Paulo"
    assert _rows(draw_table(_multiline(), borders=False), api) == expected


def test_inclinada_so_passa_com_deskew(api: PyTessBaseAPI) -> None:
    tilted = draw_table(ROWS, borders=True, tilt=1.5)
    ys, xs = grid_lines(tilted)
    assert len(ys) < 2 or len(xs) < 2  # sem grade, a página é endireitada
    _, angle = deskew(tilted)
    assert 1.0 <= abs(angle) <= 2.0
    assert _rows(tilted, api) == ROWS


def test_pdf_textual_da_palavras_em_ordem_de_cima_para_baixo(tmp_path: Path) -> None:
    path = write_pdf(tmp_path / "t.pdf", ["Alfa Beta\nGama"])
    document = pdfium.PdfDocument(path)
    try:
        page = document[0]
        words = pdf_words(page, 2.0)
        page.close()
    finally:
        document.close()
    assert [w.text for w in words] == ["Alfa", "Beta", "Gama"]
    assert words[0].cy < words[2].cy
    assert words[0].x1 < words[1].x0


def test_coluna_vazia_com_borda_e_preservada(api: PyTessBaseAPI) -> None:
    rows = [[row[0], "", row[2], ""] for row in ROWS]
    rows[0] = ["Nome", "Obs", "Valor", "Extra"]
    assert _rows(draw_table(rows, borders=True), api) == rows


@pytest.mark.parametrize("paper", [236, 200])
def test_papel_acinzentado_nao_vira_grade(api: PyTessBaseAPI, paper: int) -> None:
    image = draw_table(ROWS, borders=True).convert("L")
    image = image.point(lambda value: value * paper // 255)
    assert _rows(image, api) == ROWS


def test_papel_acinzentado_inclinado_e_endireitado(api: PyTessBaseAPI) -> None:
    image = draw_table(ROWS, borders=True, tilt=1.0).convert("L")
    image = image.point(lambda value: value * 220 // 255)
    assert _rows(image, api) == ROWS
