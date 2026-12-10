"""Executa o Converter PDF para XLSX e mantém o resultado em memória para salvar.

Lê o documento uma página por vez (``core/tools/pdf_xlsx.py``), com progresso e
cancelamento entre as páginas.
"""

from collections.abc import Collection
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from xl_utils.controllers.cnj import PAGES_SHOWN, pages_text
from xl_utils.controllers.loading import log_file
from xl_utils.core.errors import InputError
from xl_utils.core.mime import OCR_ACCEPTED, resolve_suffix
from xl_utils.core.ocr import OcrError
from xl_utils.core.paths import default_output_dir
from xl_utils.core.pdf import PdfReadError
from xl_utils.core.save import SaveItem
from xl_utils.core.tools.pdf_xlsx import (
    PdfTableCollector,
    iter_page_tables,
    page_count,
)
from xl_utils.shared.log import RunLog
from xl_utils.shared.progress import CancelToken, NullReporter, ProgressReporter

TABLE_SHEET = "TABELA"
TEXT_SHEET = "TEXTO"


@dataclass(frozen=True, slots=True)
class PdfXlsxOutcome:
    """Resultado de uma conversão; sem aba nenhuma, não há o que salvar."""

    source: Path
    item: SaveItem
    log: RunLog
    total_pages: int
    read_pages: int
    ocr_pages: int
    empty_pages: list[int]
    table_rows: int
    text_rows: int
    cancelled: bool = False

    @property
    def suggested_name(self) -> str:
        return self.item.suggested_name

    @property
    def sheets(self) -> dict[str, pd.DataFrame]:
        return self.item.sheets


def run_pdf_xlsx(
    source: Path,
    selected: Collection[str] | None = None,  # noqa: ARG001  # assinatura comum; só há a pseudo-aba
    progress: ProgressReporter | NullReporter | None = None,
    token: CancelToken | None = None,
) -> PdfXlsxOutcome:
    """Converte um PDF ou uma imagem em tabela, sem gravar.

    Erros: ``InputError`` quando o arquivo não abre ou o OCR não inicia.
    """
    reporter = progress or NullReporter()
    token = token or CancelToken()
    log = log_file(RunLog(), source)
    suffix = resolve_suffix(source, OCR_ACCEPTED)
    log.info(f"Tipo detectado: {suffix}")
    try:
        total = page_count(source, suffix)
        reporter.note(log, f"{source.name}: lendo {total} página(s)")
        collector = _read_pages(source, suffix, total, reporter, token)
    except (OcrError, PdfReadError) as error:
        raise InputError(str(error)) from error

    table = collector.table_frame()
    text = collector.text_frame()
    sheets = {
        name: frame
        for name, frame in ((TABLE_SHEET, table), (TEXT_SHEET, text))
        if not frame.empty
    }
    item = SaveItem(
        suggested_name=f"{source.stem} tabela.xlsx",
        sheets=sheets,
        output_dir=default_output_dir(source),
    )
    outcome = PdfXlsxOutcome(
        source=source,
        item=item,
        log=log,
        total_pages=total,
        read_pages=collector.total_pages,
        ocr_pages=collector.ocr_pages,
        empty_pages=list(collector.empty_pages),
        table_rows=len(table),
        text_rows=len(text),
        # Cancelar depois da última página não descarta o resultado.
        cancelled=token.cancelled and collector.total_pages < total,
    )
    _log_summary(outcome)
    return outcome


def _read_pages(
    source: Path,
    suffix: str,
    total: int,
    reporter: ProgressReporter | NullReporter,
    token: CancelToken,
) -> PdfTableCollector:
    """Lê até ``total`` páginas; cancelado, devolve o que leu até ali."""
    collector = PdfTableCollector()
    # Fechar o gerador fecha o motor de OCR, também quando cancela.
    with closing(iter_page_tables(source, suffix)) as pages:
        # O token é visto antes de pedir a próxima: ler uma página por OCR é lento.
        while collector.total_pages < total and not token.cancelled:
            page = next(pages, None)
            if page is None:
                break
            collector.add(page)
            reporter.stage(f"{source.name}: página {page.number} de {total}")
    return collector


def _log_summary(outcome: PdfXlsxOutcome) -> None:
    log = outcome.log
    read, total = outcome.read_pages, outcome.total_pages
    log.info(f"Páginas lidas: {read} de {total}")
    log.info(f"Páginas lidas por OCR: {outcome.ocr_pages}")
    if outcome.empty_pages:
        log.warning(
            f"Páginas sem conteúdo: {len(outcome.empty_pages)} "
            f"({pages_text(outcome.empty_pages, limit=PAGES_SHOWN)})"
        )
    log.info(f"Linhas na tabela: {outcome.table_rows}")
    log.info(f"Linhas de texto fora da tabela: {outcome.text_rows}")
    if read < total and not outcome.cancelled:
        log.warning(f"Só {read} de {total} página(s) puderam ser lidas")
    if outcome.cancelled:
        log.warning(f"Leitura cancelada na página {read + 1} de {total}")
        log.warning("Resultado incompleto: nada será salvo")
    elif not outcome.sheets:
        log.warning("Nenhuma tabela nem texto encontrado")
    else:
        log.success(f"Pronto para salvar: {outcome.suggested_name}")
