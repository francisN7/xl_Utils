"""Testes do Converter PDF para XLSX: documento inteiro, com dados fictícios."""

from pathlib import Path

import pytest
from pdf_helpers import PdfImageSpec, PdfPageSpec, table_stream, write_pdf_raw
from PIL import Image
from table_helpers import ROWS, draw_table

from xl_utils.core.ocr import OcrError
from xl_utils.core.table.layout import PageTable
from xl_utils.core.tools import pdf_xlsx
from xl_utils.core.tools.pdf_xlsx import (
    PageResult,
    PdfTableCollector,
    iter_page_tables,
    page_count,
    pdf_to_tables,
)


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


def test_parar_no_meio_fecha_o_motor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ended: list[bool] = []
    real = pdf_xlsx.open_word_engine

    class Spy:
        def __init__(self) -> None:
            self.api = real()

        def __getattr__(self, name: str) -> object:
            return getattr(self.api, name)

        def End(self) -> None:
            ended.append(True)
            self.api.End()

    monkeypatch.setattr(pdf_xlsx, "open_word_engine", Spy)
    path = tmp_path / "t.tiff"
    first = draw_table(ROWS, borders=True)
    first.save(path, save_all=True, append_images=[first.copy()])
    pages = iter_page_tables(path)
    next(pages)
    assert ended == []
    pages.close()
    assert ended == [True]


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


HEAD = ["Nome", "Cidade", "Valor", "Data", "Fase", "UF"]
BODY = [
    ["Ana Souza", "Santos", "1500", "01/02/2026", "Inicial", "SP"],
    ["Bruno Lima", "Campinas", "320", "03/04/2026", "Recurso", "SP"],
    ["Carla Dias", "Niteroi", "87", "05/06/2026", "Final", "RJ"],
    ["Davi Rocha", "Contagem", "940", "07/08/2026", "Inicial", "MG"],
]


def _report_page(rows: list[list[str]], number: int, borders: bool) -> PdfPageSpec:
    return PdfPageSpec(
        table_stream(
            [HEAD, *rows],
            title="Relatorio",
            note="Nota: valores em reais.",
            footer="Documento ficticio",
            page_label=f"Página {number} de 2",
            borders=borders,
        )
    )


@pytest.mark.parametrize("borders", [True, False])
def test_duas_paginas_viram_uma_tabela_e_a_aba_texto(
    tmp_path: Path, borders: bool
) -> None:
    pages = [_report_page(BODY[:2], 1, borders), _report_page(BODY[2:], 2, borders)]
    table, text = pdf_to_tables(write_pdf_raw(tmp_path / "r.pdf", pages))
    assert list(table.columns) == HEAD
    assert table.values.tolist() == BODY
    assert list(text.columns) == ["TEXTO", "PÁGINA", "TIPO PRESUMIDO"]
    first = text[text["PÁGINA"] == "1"]
    assert dict(zip(first["TEXTO"], first["TIPO PRESUMIDO"], strict=True)) == {
        "Relatorio": "título",
        "Nota: valores em reais.": "nota",
        "Documento ficticio": "rodapé",
        "Página 1 de 2": "numeração de página",
    }
    assert set(text["PÁGINA"]) == {"1", "2"}


def test_pdf_misto_emenda_a_pagina_escaneada(tmp_path: Path) -> None:
    scan = draw_table([ROWS[0], ROWS[3]], borders=True)
    pages = [
        PdfPageSpec(table_stream(ROWS[:3])),
        PdfPageSpec(image=_picture(scan)),
    ]
    collector = PdfTableCollector()
    for result in iter_page_tables(write_pdf_raw(tmp_path / "m.pdf", pages)):
        collector.add(result)
    table = collector.table_frame()
    assert [list(table.columns), *table.values.tolist()] == ROWS
    assert (collector.total_pages, collector.ocr_pages) == (2, 1)


def _page(number: int, rows: list[list[str]]) -> PageResult:
    return PageResult(number, PageTable(rows), 800, "texto")


def test_coluna_a_mais_e_completada_e_dado_igual_ao_cabecalho_fica() -> None:
    collector = PdfTableCollector()
    collector.add(_page(1, [["A", "B"], ["1", "2"]]))
    collector.add(_page(2, [["a ", "b", ""], ["3", "4", "5"], ["A", "B", ""]]))
    table = collector.table_frame()
    assert list(table.columns) == ["A", "B", "COLUNA 3"]
    assert table.values.tolist() == [["1", "2", ""], ["3", "4", "5"], ["A", "B", ""]]


def test_cabecalho_vazio_ou_repetido_ganha_nome() -> None:
    collector = PdfTableCollector()
    collector.add(_page(1, [["Valor", "", "Valor"], ["1", "2", "3"]]))
    assert list(collector.table_frame().columns) == ["Valor", "COLUNA 2", "Valor (2)"]


def test_documento_sem_tabela_devolve_vazio_e_conta_paginas_em_branco() -> None:
    collector = PdfTableCollector()
    collector.add(PageResult(1, None, 800, "ocr"))
    assert collector.table_frame().empty
    assert collector.text_frame().empty
    assert collector.empty_pages == [1]


def test_suffix_vence_a_extensao_do_nome(tmp_path: Path) -> None:
    path = write_pdf_raw(tmp_path / "t.png", [PdfPageSpec(table_stream(ROWS))])
    assert page_count(path, ".pdf") == 1
    (page,) = iter_page_tables(path, ".pdf")
    assert page.source == "texto"


def test_conta_os_quadros_do_tiff(tmp_path: Path) -> None:
    path = tmp_path / "d.tiff"
    frame = Image.new("L", (40, 40), "white")
    frame.save(path, save_all=True, append_images=[frame.copy()])
    assert page_count(path) == 2


def test_contar_imagem_ilegivel_da_erro_de_ocr(tmp_path: Path) -> None:
    path = tmp_path / "ruim.png"
    path.write_bytes(b"nada")
    with pytest.raises(OcrError):
        page_count(path)


def test_falha_do_motor_no_meio_da_pagina_vira_erro_de_ocr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Broken:
        def SetImage(self, _image: object) -> None:
            raise RuntimeError("motor quebrou")

        def End(self) -> None:
            pass

    monkeypatch.setattr(pdf_xlsx, "open_word_engine", Broken)
    path = tmp_path / "t.png"
    draw_table(ROWS, borders=True).save(path)
    with pytest.raises(OcrError, match="página 1"):
        list(iter_page_tables(path))


def test_jpeg_com_ruido_mantem_a_tabela(tmp_path: Path) -> None:
    clean = draw_table(ROWS, borders=True).convert("L")
    noise = Image.effect_noise(clean.size, 24)
    path = tmp_path / "ruido.jpg"
    Image.blend(clean, noise, 0.15).save(path, quality=35)
    (page,) = iter_page_tables(path)
    assert page.table is not None
    assert page.table.rows == ROWS


def test_fonte_pequena_mantem_a_tabela(tmp_path: Path) -> None:
    path = tmp_path / "pequena.png"
    draw_table(ROWS, borders=True, size=12).save(path)
    (page,) = iter_page_tables(path)
    assert page.table is not None
    assert page.table.rows == ROWS


def test_falha_so_na_releitura_ampliada_mantem_a_primeira(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = PageTable(ROWS, word_height=1)

    def read(_image: object, _api: object, *, scale: float) -> PageTable:
        if scale == pdf_xlsx.SMALL_SCALE:
            raise OcrError("falhou")
        return first

    monkeypatch.setattr(pdf_xlsx, "table_from_image", read)
    path = tmp_path / "t.png"
    draw_table(ROWS, borders=True).save(path)
    (page,) = iter_page_tables(path)
    assert page.table is first
