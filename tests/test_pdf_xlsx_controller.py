"""Testes do controller do Converter PDF para XLSX (PDF com texto, sem OCR)."""

from pathlib import Path

import pypdfium2 as pdfium
import pytest
from pdf_helpers import PdfPageSpec, table_stream, write_pdf_raw
from table_helpers import ROWS

from xl_utils.controllers.pdf_xlsx import run_pdf_xlsx
from xl_utils.core.errors import InputError
from xl_utils.core.tools import pdf_xlsx
from xl_utils.shared.progress import CancelToken, NullReporter


class _Stages(NullReporter):
    def __init__(self, token: CancelToken | None = None) -> None:
        self.stages: list[str] = []
        self._token = token

    def stage(self, message: str) -> None:
        self.stages.append(message)
        if self._token is not None and "página 1 de" in message:
            self._token.cancel()


def _pdf(path: Path, pages: int = 1) -> Path:
    return write_pdf_raw(path, [PdfPageSpec(table_stream(ROWS))] * pages)


def test_converte_em_tabela_com_nome_sugerido(tmp_path: Path) -> None:
    outcome = run_pdf_xlsx(_pdf(tmp_path / "doc.pdf"))
    assert list(outcome.sheets) == ["TABELA"]
    assert list(outcome.sheets["TABELA"].columns) == ROWS[0]
    assert outcome.suggested_name == "doc tabela.xlsx"
    assert outcome.table_rows == len(ROWS) - 1
    assert (outcome.read_pages, outcome.ocr_pages) == (1, 0)
    assert not outcome.cancelled


def test_progresso_a_cada_pagina(tmp_path: Path) -> None:
    reporter = _Stages()
    run_pdf_xlsx(_pdf(tmp_path / "doc.pdf", 3), progress=reporter)
    pages = [stage for stage in reporter.stages if " de 3" in stage]
    assert pages == [f"doc.pdf: página {n} de 3" for n in (1, 2, 3)]


def test_cancelar_para_antes_da_proxima_pagina(tmp_path: Path) -> None:
    token = CancelToken()
    outcome = run_pdf_xlsx(
        _pdf(tmp_path / "doc.pdf", 3), progress=_Stages(token), token=token
    )
    assert outcome.cancelled
    assert (outcome.read_pages, outcome.total_pages) == (1, 3)


def test_pdf_corrompido_vira_erro_de_entrada(tmp_path: Path) -> None:
    path = tmp_path / "ruim.pdf"
    path.write_bytes(b"%PDF-1.4\nlixo")
    with pytest.raises(InputError, match="Não foi possível abrir o PDF"):
        run_pdf_xlsx(path)


def test_pagina_danificada_vira_erro_de_entrada(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_args: object) -> None:
        raise pdfium.PdfiumError("página ilegível")

    monkeypatch.setattr(pdf_xlsx, "_pdf_page", fail)
    with pytest.raises(InputError, match="a página 1 de doc.pdf"):
        run_pdf_xlsx(_pdf(tmp_path / "doc.pdf"))


def test_pdf_com_extensao_errada_e_lido_pelo_conteudo(tmp_path: Path) -> None:
    outcome = run_pdf_xlsx(_pdf(tmp_path / "doc.png"))
    assert list(outcome.sheets) == ["TABELA"]


def test_pagina_vazia_nao_gera_aba(tmp_path: Path) -> None:
    path = write_pdf_raw(tmp_path / "vazio.pdf", [PdfPageSpec()])
    outcome = run_pdf_xlsx(path)
    assert outcome.sheets == {}
    assert outcome.empty_pages == [1]
