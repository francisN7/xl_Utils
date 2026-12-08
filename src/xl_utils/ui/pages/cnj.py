"""Ligação da página com a ferramenta de extração de CNJ."""

from xl_utils.controllers.cnj import CnjOutcome, run_cnj
from xl_utils.shared.progress import CancelToken, NullReporter, ProgressReporter
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.pages.batch import (
    append_outcomes,
    pending_files,
    prefixed_frames,
    report_cancelled,
)
from xl_utils.ui.state import ToolState


def run(
    state: ToolState,
    result: ResultPanel,
    progress: ProgressReporter | NullReporter,
    token: CancelToken,
) -> None:
    """Extrai CNJs de cada arquivo selecionado e mostra o lote."""
    if not state.files:
        result.set_info(
            "Selecione um arquivo",
            "Escolha uma planilha ou um PDF para extrair as numerações CNJ.",
        )
        return

    pending = pending_files(state, result)
    if pending is None:
        return

    outcomes = []
    partial: CnjOutcome | None = None
    cancelled = False
    for source, selected in pending:
        if token.cancelled:
            cancelled = True
            break
        progress.file_started(source.name)
        outcome = run_cnj(source, selected=selected, progress=progress, token=token)
        if outcome.cancelled:
            # PDF parado no meio: a lista dele está incompleta, não entra.
            partial = outcome
            cancelled = True
            break
        outcomes.append(outcome)
        progress.file_done(source.name)
    append_outcomes(state, outcomes)
    if partial is not None:
        # O log parcial vem depois dos arquivos concluídos, na ordem do lote.
        append_outcomes(state, [partial])
    frames = prefixed_frames(outcomes, lambda outcome: outcome.sheets)
    if cancelled:
        report_cancelled(state, result, frames, len(outcomes), len(pending))
        return
    state.result = frames
    state.save_items = [outcome.item for outcome in outcomes]

    unique = sum(len(outcome.cnjs) for outcome in outcomes)
    duplicates = sum(outcome.duplicates for outcome in outcomes)
    notes = _pdf_notes(outcomes)
    scanned = [outcome for outcome in outcomes if outcome.without_text]
    if scanned and not unique:
        state.message = "PDF sem texto selecionável"
        names = ", ".join(outcome.source.name for outcome in scanned)
        result.set_info(
            state.message,
            f"{names}: nenhuma página tem texto para ler (PDF escaneado ou "
            "só imagem). A leitura por OCR ainda não existe.",
        )
        state.save_items.clear()
        state.result = None
        return
    if unique:
        state.message = f"{len(outcomes)} arquivo(s), {unique} CNJ(s) único(s)"
        title = (
            "Listas de CNJs geradas" if len(outcomes) > 1 else "Lista de CNJs gerada"
        )
        result.set_ready(
            frames,
            title,
            " · ".join([state.message, f"{duplicates} duplicado(s)", *notes]),
        )
    else:
        state.message = "Nenhum CNJ encontrado"
        detail = (
            "O arquivo não contém numeração no padrão CNJ."
            if len(outcomes) == 1
            else "Os arquivos não contêm numeração no padrão CNJ."
        )
        result.set_ready(frames, state.message, " · ".join([detail, *notes]))


def _pdf_notes(outcomes: list[CnjOutcome]) -> list[str]:
    """Avisos do PDF para o resumo: páginas sem texto e quase CNJ."""
    notes = []
    empty = sum(len(outcome.empty_pages) for outcome in outcomes)
    if empty:
        notes.append(f"{empty} página(s) sem texto")
    near = sum(len(outcome.near) for outcome in outcomes)
    if near:
        notes.append(f"{near} quase CNJ para revisar (aba REVISAR)")
    return notes
