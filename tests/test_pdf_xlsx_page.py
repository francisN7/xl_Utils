"""Testes da página do Converter PDF para XLSX (PDF com texto, sem OCR)."""

from pathlib import Path

from pdf_helpers import PdfPageSpec, table_stream, write_pdf_raw
from PIL import Image
from table_helpers import ROWS

from xl_utils.core.io import IMAGE_SHEET, PDF_SHEET
from xl_utils.core.mime import OCR_ACCEPTED
from xl_utils.ui.components.tool_layout import ToolLayout
from xl_utils.ui.pages.pdf_xlsx import run


def _layout() -> ToolLayout:
    return ToolLayout(
        "Converter PDF para XLSX",
        "Teste",
        multiple_files=True,
        default_all_sheets=True,
        run_handler=run,
        accepted=OCR_ACCEPTED,
    )


def _pdf(path: Path) -> Path:
    return write_pdf_raw(path, [PdfPageSpec(table_stream(ROWS))])


def _numbers(layout: ToolLayout) -> dict[str, str]:
    columns = layout.result.stats.control.controls
    return {column.controls[1].value: column.controls[0].value for column in columns}


def test_pdf_e_imagem_ganham_pseudo_aba(tmp_path: Path) -> None:
    pdf = _pdf(tmp_path / "doc.pdf")
    picture = tmp_path / "foto.png"
    Image.new("L", (40, 40), "white").save(picture)
    layout = _layout()
    layout.file_input.set_files([pdf, picture])

    assert layout.state.sheet_names[pdf] == [PDF_SHEET]
    assert layout.state.sheet_names[picture] == [IMAGE_SHEET]


def test_resultado_pronto_mostra_os_quatro_numeros(tmp_path: Path) -> None:
    layout = _layout()
    layout.file_input.set_files([_pdf(tmp_path / "doc.pdf")])

    layout.runner._run()

    assert layout.result.kind == "ready"
    assert layout.result.status == "Tabela pronta para salvar"
    assert layout.result.stats.control.visible
    assert _numbers(layout) == {
        "linhas": str(len(ROWS) - 1),
        "páginas": "1",
        "por OCR": "0",
        "sem conteúdo": "0",
    }
    assert [item.suggested_name for item in layout.state.save_items] == [
        "doc tabela.xlsx"
    ]


def test_numeros_somem_fora_do_resultado_pronto(tmp_path: Path) -> None:
    layout = _layout()
    layout.file_input.set_files([_pdf(tmp_path / "doc.pdf")])
    layout.runner._run()

    layout.result.set_saving()
    assert not layout.result.stats.control.visible
    layout.result.back_to_ready()
    assert layout.result.stats.control.visible


def test_documento_vazio_avisa_e_nao_salva(tmp_path: Path) -> None:
    empty = write_pdf_raw(tmp_path / "vazio.pdf", [PdfPageSpec()])
    layout = _layout()
    layout.file_input.set_files([empty])

    layout.runner._run()

    assert layout.result.kind == "info"
    assert layout.result.status == "Nenhuma tabela nem texto encontrado"
    assert layout.result.detail == "vazio.pdf não tem conteúdo que dê para ler."
    assert not layout.state.save_items


def test_planilha_e_recusada(tmp_path: Path) -> None:
    sheet = tmp_path / "dados.csv"
    sheet.write_text("a,b\n1,2\n", encoding="utf-8")
    layout = _layout()
    layout.file_input.set_files([sheet])

    layout.runner._run()

    assert layout.result.status == "Não foi possível identificar o formato"


def test_lote_avisa_qual_arquivo_nao_gerou_planilha(tmp_path: Path) -> None:
    empty = write_pdf_raw(tmp_path / "vazio.pdf", [PdfPageSpec()])
    layout = _layout()
    layout.file_input.set_files([_pdf(tmp_path / "doc.pdf"), empty])

    layout.runner._run()

    assert layout.result.kind == "ready"
    assert layout.result.detail == "vazio.pdf não tem conteúdo que dê para ler."
    assert len(layout.state.save_items) == 1


def test_arquivos_com_o_mesmo_nome_base_ficam_os_dois_na_previa(
    tmp_path: Path,
) -> None:
    # O segundo é um PDF com extensão de imagem: é lido pelo conteúdo.
    files = [_pdf(tmp_path / "scan.pdf"), _pdf(tmp_path / "scan.jpg")]
    layout = _layout()
    layout.file_input.set_files(files)

    layout.runner._run()

    assert layout.result.status == "Tabelas prontas para salvar"
    assert layout.state.result is not None
    assert list(layout.state.result) == ["scan.pdf · TABELA", "scan.jpg · TABELA"]
