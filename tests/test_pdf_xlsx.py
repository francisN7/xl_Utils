"""Testes do Converter PDF para XLSX: documento inteiro, com dados fictícios."""

from pathlib import Path

import pytest
from pdf_helpers import PdfImageSpec, PdfPageSpec, table_stream, write_pdf_raw
from PIL import Image
from table_helpers import ROWS, draw_table

from xl_utils.core.ocr import OcrError
from xl_utils.core.tools import pdf_xlsx
from xl_utils.core.tools.pdf_xlsx import iter_page_tables


def _picture(image: Image.Image, width: float = 515) -> PdfImageSpec:
    height = width * image.height / image.width
    return PdfImageSpec(image, 40, 780 - height, width, height)


def _forbid_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail() -> None:
        raise AssertionError("o OCR não devia abrir")

    monkeypatch.setattr(pdf_xlsx, "open_word_engine", fail)


def test_pdf_textual_nao_abre_o_ocr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_engine(monkeypatch)
    path = write_pdf_raw(tmp_path / "t.pdf", [PdfPageSpec(table_stream(ROWS))])
    (page,) = iter_page_tables(path)
    assert page.source == "texto"
    assert page.table is not None
    assert page.table.rows == ROWS


def test_pagina_so_com_imagem_vai_para_o_ocr(tmp_path: Path) -> None:
    picture = _picture(draw_table(ROWS, borders=True))
    path = write_pdf_raw(tmp_path / "e.pdf", [PdfPageSpec(image=picture)])
    (page,) = iter_page_tables(path)
    assert page.source == "ocr"
    assert page.table is not None
    assert page.table.rows == ROWS


def test_imagem_grande_sem_tabela_no_texto_vai_para_o_ocr(tmp_path: Path) -> None:
    table = draw_table(ROWS, borders=True)
    scan = Image.new("RGB", (table.width, table.width * 3 // 4), "white")
    scan.paste(table)  # cobre bem mais que 1/4 da página
    spec = PdfPageSpec("BT /F1 9 Tf 270 25 Td (1) Tj ET", _picture(scan))
    (page,) = iter_page_tables(write_pdf_raw(tmp_path / "m.pdf", [spec]))
    assert page.source == "ocr"


def test_logotipo_nao_desvia_para_o_ocr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_engine(monkeypatch)
    logo = PdfImageSpec(Image.new("L", (40, 40), 0), 500, 780, 40, 40)
    spec = PdfPageSpec("BT /F1 10 Tf 50 700 Td (Aviso geral) Tj ET", logo)
    (page,) = iter_page_tables(write_pdf_raw(tmp_path / "l.pdf", [spec]))
    assert page.source == "texto"
    assert page.table is not None
    assert page.table.rows == []
    assert [line.text for line in page.table.outside] == ["Aviso geral"]


def test_png_e_uma_pagina(tmp_path: Path) -> None:
    path = tmp_path / "t.png"
    draw_table(ROWS, borders=True).save(path)
    (page,) = iter_page_tables(path)
    assert (page.number, page.source) == (1, "ocr")


def test_tiff_de_dois_quadros_sao_duas_paginas(tmp_path: Path) -> None:
    path = tmp_path / "t.tiff"
    first = draw_table(ROWS, borders=True)
    first.save(path, save_all=True, append_images=[first.copy()])
    pages = list(iter_page_tables(path))
    assert [page.number for page in pages] == [1, 2]
    assert all(page.table is not None and page.table.rows == ROWS for page in pages)


def test_pagina_em_branco_nao_tem_tabela(tmp_path: Path) -> None:
    path = tmp_path / "branco.png"
    Image.new("L", (600, 800), 255).save(path)
    (page,) = iter_page_tables(path)
    assert page.table is None


def test_pdf_corrompido_vira_erro_de_ocr(tmp_path: Path) -> None:
    path = tmp_path / "x.pdf"
    path.write_bytes(b"isto nao e um pdf")
    with pytest.raises(OcrError, match=r"x\.pdf"):
        list(iter_page_tables(path))
