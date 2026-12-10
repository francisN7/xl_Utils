"""Auxiliares para ferramentas que processam vários arquivos numa execução."""

from collections import Counter
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import pandas as pd

from xl_utils.shared.log import RunLog
from xl_utils.shared.progress import CancelToken, NullReporter, ProgressReporter
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.state import ToolState

Pending = list[tuple[Path, Collection[str] | None]]


class Outcome(Protocol):
    """Estrutura comum aos dataclasses de resultado de cada ferramenta."""

    @property
    def source(self) -> Path: ...

    @property
    def log(self) -> RunLog: ...


class Logged(Protocol):
    """Resultado que só expõe o log (ex.: o do Mesclar, sem arquivo único)."""

    @property
    def log(self) -> RunLog: ...


@dataclass(slots=True)
class BatchRun[T: Outcome]:
    """O que o laço do lote produziu: concluídos, parcial e se parou."""

    outcomes: list[T] = field(default_factory=list)
    partial: T | None = None
    cancelled: bool = False

    @property
    def logged(self) -> list[T]:
        """Concluídos e, no fim, o parcial: a ordem do log do lote."""
        return [*self.outcomes, self.partial] if self.partial else self.outcomes


def run_each[T: Outcome](
    pending: Pending,
    token: CancelToken,
    progress: ProgressReporter | NullReporter,
    call: Callable[[Path, Collection[str] | None], T],
) -> BatchRun[T]:
    """Roda ``call`` em cada arquivo, na thread de trabalho, sem tocar na tela.

    O cancelamento vale entre arquivos; um resultado com ``cancelled``
    verdadeiro (PDF parado no meio) vira ``partial``: o log entra, a tabela não.
    """
    run = BatchRun[T]()
    for source, selected in pending:
        if token.cancelled:
            run.cancelled = True
            break
        progress.file_started(source.name)
        outcome = call(source, selected)
        if getattr(outcome, "cancelled", False):
            run.partial = outcome
            run.cancelled = True
            break
        run.outcomes.append(outcome)
        progress.file_done(source.name)
    return run


def pending_files(state: ToolState, result: ResultPanel) -> Pending | None:
    """Devolve os arquivos a rodar, ou avisa quando um arquivo não tem aba."""
    pending: Pending = []
    for source in state.files:
        selected = state.selected_sheets.get(source)
        if selected is not None and not selected:
            result.set_info(
                "Selecione ao menos uma aba",
                f"Marque uma aba de {source.name} antes de executar.",
            )
            return None
        pending.append((source, selected))
    return pending


def join_logs(outcomes: Sequence[Logged]) -> RunLog:
    """Concatena os logs por arquivo, com uma linha em branco entre arquivos."""
    log = RunLog()
    for outcome in outcomes:
        if log:
            log.info("")
        log.extend(outcome.log)
    return log


def append_outcomes(state: ToolState, outcomes: Sequence[Logged]) -> None:
    """Acrescenta os logs dos resultados ao log de execução do estado."""
    log = state.log or RunLog()
    log.extend(join_logs(outcomes))
    state.log = log


def report_cancelled(
    state: ToolState,
    result: ResultPanel,
    frames: dict[str, pd.DataFrame],
    processed: int,
    total: int,
) -> None:
    """Mantém o que já foi calculado e fecha sem liberar a gravação."""
    log = state.log or RunLog()
    log.warning(f"Cancelado: {processed} de {total} arquivo(s) processado(s)")
    state.log = log
    state.result = frames or None
    state.save_items.clear()
    state.message = f"Cancelado após {processed} de {total} arquivo(s)"
    result.set_cancelled(
        frames,
        "Execução cancelada",
        f"{processed} de {total} arquivo(s) processado(s) · nada foi gravado",
    )


def prefixed_frames[T: Outcome](
    outcomes: Sequence[T],
    frames_of: Callable[[T], dict[str, pd.DataFrame]],
) -> dict[str, pd.DataFrame]:
    """Identifica a prévia pelo arquivo quando vários rodam juntos."""
    if len(outcomes) == 1:
        return frames_of(outcomes[0])
    # ``scan.pdf`` e ``scan.jpg``: com o nome base repetido, vale o nome inteiro,
    # senão uma aba apaga a outra.
    stems = Counter(outcome.source.stem for outcome in outcomes)
    return {
        f"{_file_label(outcome.source, stems)} · {name}": frame
        for outcome in outcomes
        for name, frame in frames_of(outcome).items()
    }


def _file_label(source: Path, stems: Counter[str]) -> str:
    return source.name if stems[source.stem] > 1 else source.stem
