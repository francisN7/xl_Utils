"""Prelúdio comum das ferramentas: ler, filtrar abas e registrar no log.

Uma fonte só para a ordem do log de diagnóstico: ``Arquivo`` → lendo e
limpando → planilha carregada → ``Tipo detectado``.
"""

from collections.abc import Collection
from pathlib import Path

import pandas as pd

from xl_utils.core.mime import resolve_suffix
from xl_utils.core.tools.all_str import prepare_workbook
from xl_utils.core.tools.sheets import filter_sheets
from xl_utils.shared.log import RunLog
from xl_utils.shared.progress import NullReporter, ProgressReporter


def log_file(log: RunLog, source: Path) -> RunLog:
    """Abre o bloco do arquivo no log (``Arquivo: nome``)."""
    return log.info(f"Arquivo: {source.name}")


def load_selected(
    source: Path,
    selected: Collection[str] | None,
    log: RunLog,
    reporter: ProgressReporter | NullReporter,
) -> dict[str, pd.DataFrame]:
    """Lê ``source`` pelo pipeline do ``all_str`` e devolve as abas marcadas."""
    log_file(log, source)
    reporter.note(log, f"{source.name}: lendo e limpando planilha")
    sheets = filter_sheets(prepare_workbook(source), selected)
    reporter.note(log, f"{source.name}: planilha carregada · {len(sheets)} aba(s)")
    log.info(f"Tipo detectado: {resolve_suffix(source)}")
    return sheets


__all__ = ["load_selected", "log_file"]
