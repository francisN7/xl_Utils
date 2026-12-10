"""Ligação da página com o Converter PDF para XLSX."""

from xl_utils.controllers.pdf_xlsx import TABLE_SHEET, PdfXlsxOutcome, run_pdf_xlsx
from xl_utils.shared.progress import CancelToken, NullReporter, ProgressReporter
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.components.result_stats import Stat
from xl_utils.ui.pages.batch import (
    append_outcomes,
    pending_files,
    prefixed_frames,
    report_cancelled,
    run_each,
)
from xl_utils.ui.state import ToolState


def run(
    state: ToolState,
    result: ResultPanel,
    progress: ProgressReporter | NullReporter,
    token: CancelToken,
) -> None:
    """Converte cada PDF ou imagem selecionado e mostra o lote."""
    if not state.files:
        result.set_info(
            "Selecione um arquivo",
            "Escolha um PDF ou uma imagem para converter em planilha.",
        )
        return

    pending = pending_files(state, result)
    if pending is None:
        return

    batch = run_each(
        pending,
        token,
        progress,
        lambda source, selected: run_pdf_xlsx(
            source, selected=selected, progress=progress, token=token
        ),
    )
    outcomes = batch.outcomes
    append_outcomes(state, batch.logged)
    frames = prefixed_frames(outcomes, lambda outcome: outcome.sheets)
    if batch.cancelled:
        report_cancelled(state, result, frames, len(outcomes), len(pending))
        return

    # Arquivo sem conteúdo não gera planilha, mas conta nos números do lote.
    items = [outcome.item for outcome in outcomes if outcome.sheets]
    if not items:
        _show_nothing_found(state, result, outcomes)
        return
    state.result = frames
    state.save_items = items

    rows = sum(outcome.table_rows for outcome in outcomes)
    state.message = f"{len(items)} arquivo(s), {rows} linha(s)"
    empty = [outcome for outcome in outcomes if not outcome.sheets]
    result.set_ready(
        frames,
        _title(outcomes, len(items)),
        _nothing_to_read(empty) if empty else "",
        stats=_stats(outcomes),
    )


def _show_nothing_found(
    state: ToolState, result: ResultPanel, outcomes: list[PdfXlsxOutcome]
) -> None:
    state.message = "Nenhuma tabela nem texto encontrado"
    result.set_info(state.message, _nothing_to_read(outcomes))
    state.save_items.clear()
    state.result = None


def _nothing_to_read(outcomes: list[PdfXlsxOutcome]) -> str:
    names = ", ".join(outcome.source.name for outcome in outcomes)
    verb = "tem" if len(outcomes) == 1 else "têm"
    return f"{names} não {verb} conteúdo que dê para ler."


def _title(outcomes: list[PdfXlsxOutcome], files: int) -> str:
    # Sem nenhuma tabela, o que se salva é só a aba TEXTO.
    if not any(TABLE_SHEET in outcome.sheets for outcome in outcomes):
        return "Texto pronto para salvar"
    return "Tabelas prontas para salvar" if files > 1 else "Tabela pronta para salvar"


def _stats(outcomes: list[PdfXlsxOutcome]) -> list[Stat]:
    """Os quatro números aparecem sempre, para não mudarem de lugar."""
    return [
        Stat(sum(outcome.table_rows for outcome in outcomes), "linhas"),
        Stat(sum(outcome.read_pages for outcome in outcomes), "páginas"),
        Stat(sum(outcome.ocr_pages for outcome in outcomes), "por OCR"),
        Stat(sum(len(outcome.empty_pages) for outcome in outcomes), "sem conteúdo"),
    ]
