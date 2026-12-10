"""Extrair CNJs com PDF: controller, página e aceite só nesta ferramenta."""

from pathlib import Path

import pytest
from pdf_helpers import write_pdf

from xl_utils.controllers.cnj import run_cnj
from xl_utils.core.io import PDF_SHEET
from xl_utils.core.mime import PDF_ACCEPTED
from xl_utils.shared.progress import CancelToken, ProgressReporter
from xl_utils.ui.components.tool_layout import ToolLayout
from xl_utils.ui.pages.cnj import run as run_cnj_page
from xl_utils.ui.pages.registry import TOOLS

FIRST = "0001234-56.2024.8.26.0100"
SECOND = "0009999-99.2024.8.26.0100"
NEAR = "0001234-56.2024.8.26.010"


@pytest.fixture
def processos_pdf(tmp_path: Path) -> Path:
    return write_pdf(
        tmp_path / "processos.pdf",
        [
            f"Autos {FIRST}\nvinculado 00099\n99-99.2024.8.26.0100",
            None,
            f"Repetido {FIRST} e quase {NEAR}",
        ],
    )


def _cnj_layout() -> ToolLayout:
    return ToolLayout(
        "Extrair CNJs",
        "Teste",
        multiple_files=True,
        default_all_sheets=True,
        run_handler=run_cnj_page,
        accepted=PDF_ACCEPTED,
    )


def test_run_cnj_reads_pdf_with_pages_near_and_empty(processos_pdf: Path) -> None:
    outcome = run_cnj(processos_pdf)

    assert outcome.is_pdf
    assert outcome.cnjs == [FIRST, SECOND]
    assert outcome.found == 3
    assert outcome.total_pages == 3
    assert outcome.empty_pages == [2]
    assert outcome.near == [(NEAR, 3)]
    processos = outcome.sheets["PROCESSOS"]
    assert list(processos.columns) == ["PROCESSOS", "PÁGINAS"]
    assert processos["PÁGINAS"].tolist() == ["1, 3", "1"]
    revisar = outcome.sheets["REVISAR"]
    assert revisar.to_dict("list") == {"VALOR": [NEAR], "PÁGINA": ["3"]}
    log = outcome.log.to_text()
    assert "Páginas sem texto selecionável: 1 (2)" in log
    assert "Quase CNJ" in log


def test_run_cnj_pdf_reports_page_progress(processos_pdf: Path) -> None:
    events = []
    run_cnj(processos_pdf, progress=ProgressReporter(events.append))

    assert any("página 3 de 3" in event.text for event in events)


def test_run_cnj_pdf_without_review_sheet_when_all_valid(tmp_path: Path) -> None:
    source = write_pdf(tmp_path / "ok.pdf", [FIRST])

    assert list(run_cnj(source).sheets) == ["PROCESSOS"]


def test_run_cnj_pdf_stops_between_pages_when_cancelled(
    processos_pdf: Path,
) -> None:
    token = CancelToken()
    token.cancel()

    outcome = run_cnj(processos_pdf, token=token)

    assert outcome.cancelled
    assert outcome.total_pages == 0
    # Nenhuma página lida não é PDF escaneado, e lista incompleta não fica
    # "pronta para salvar".
    assert not outcome.without_text
    lines = outcome.log.to_text()
    assert "[OK]" not in lines
    assert "lista incompleta" in lines.lower()


def test_run_cnj_pdf_marks_a_scanned_pdf(tmp_path: Path) -> None:
    scanned = write_pdf(tmp_path / "escaneado.pdf", [None, None])

    outcome = run_cnj(scanned)

    assert outcome.without_text
    assert not outcome.cancelled


def test_only_tools_that_declare_pdf_accept_it(processos_pdf: Path) -> None:
    cnj = _cnj_layout()
    other = ToolLayout("Outra", "Teste", multiple_files=True)

    assert cnj.file_input._extensions == [
        "xlsx",
        "xlsm",
        "xls",
        "csv",
        "html",
        "htm",
        "pdf",
    ]
    assert other.file_input._extensions == ["xlsx", "xlsm", "xls", "csv", "html", "htm"]
    with_pdf = [tool.id for tool in TOOLS if "PDF" in tool.description]
    assert with_pdf == ["pdf_xlsx", "cnj"]

    other.file_input.set_files([processos_pdf])
    other.runner._run()
    assert other.result.status == "Não foi possível identificar o formato"


def test_pdf_gets_a_single_pseudo_sheet(processos_pdf: Path) -> None:
    layout = _cnj_layout()
    layout.file_input.set_files([processos_pdf])

    assert layout.state.sheet_names[processos_pdf] == [PDF_SHEET]


def test_cnj_page_summarizes_pdf_notes(processos_pdf: Path) -> None:
    layout = _cnj_layout()
    layout.file_input.set_files([processos_pdf])

    layout.runner._run()

    assert layout.result.kind == "ready"
    detail = str(layout.result.detail)
    assert "2 CNJ(s) único(s)" in detail
    assert "1 página(s) sem texto" in detail
    assert "1 quase CNJ para revisar" in detail
    assert set(layout.state.result or {}) == {"PROCESSOS", "REVISAR"}


def test_cnj_page_warns_when_pdf_has_no_text(tmp_path: Path) -> None:
    scanned = write_pdf(tmp_path / "escaneado.pdf", [None, None])
    layout = _cnj_layout()
    layout.file_input.set_files([scanned])

    layout.runner._run()

    assert layout.result.kind == "info"
    assert layout.result.status == "PDF sem texto selecionável"
    assert "escaneado.pdf" in str(layout.result.detail)
    assert "Converter PDF para XLSX" in str(layout.result.detail)
    assert not layout.state.save_items


def test_cancel_in_the_second_pdf_keeps_the_log_in_order(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """E1-11: o log parcial do 2º PDF entra depois do log do 1º."""
    import xl_utils.ui.pages.cnj as cnj_page

    first = write_pdf(tmp_path / "primeiro.pdf", [f"Autos {FIRST}"])
    second = write_pdf(tmp_path / "segundo.pdf", [f"Autos {SECOND}", None])
    third = write_pdf(tmp_path / "terceiro.pdf", [f"Autos {FIRST}"])
    layout = _cnj_layout()
    layout.state.select_files([first, second, third])
    layout.state.set_sheet_names(
        {path: [PDF_SHEET] for path in (first, second, third)}, all_sheets=True
    )
    real = cnj_page.run_cnj

    def cancel_on_second(source: Path, **kwargs):
        if source == second:
            kwargs["token"].cancel()
        return real(source, **kwargs)

    monkeypatch.setattr(cnj_page, "run_cnj", cancel_on_second)
    layout.runner._begin([])
    token = layout.runner._token
    assert token is not None
    cnj_page.run(layout.state, layout.result, ProgressReporter(lambda _e: None), token)

    log = layout.state.log.to_text()  # type: ignore[union-attr]
    assert log.index("primeiro.pdf") < log.index("segundo.pdf")
    assert "terceiro.pdf" not in log.split("Lendo 3 arquivo(s)...")[-1]
