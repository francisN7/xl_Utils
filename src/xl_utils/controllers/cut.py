"""Executa o recorte e mantém cada parte em memória para salvar."""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from xl_utils.core.errors import InputError
from xl_utils.core.io import read_headers
from xl_utils.core.mime import resolve_suffix
from xl_utils.core.paths import default_output_dir, safe_file_part
from xl_utils.core.save import SaveItem
from xl_utils.core.tools.all_str import prepare_workbook
from xl_utils.core.tools.cut import split_workbook, split_workbook_by_parts
from xl_utils.core.tools.sheets import filter_sheets
from xl_utils.core.tools.sort import SortKey, sort_frame
from xl_utils.shared.log import RunLog
from xl_utils.shared.progress import NullReporter, ProgressReporter


@dataclass(frozen=True, slots=True)
class CutOutcome:
    """Resultado de uma execução de recorte."""

    source: Path
    items: list[SaveItem]
    parts: dict[str, list[pd.DataFrame]]
    preview: dict[str, pd.DataFrame]
    log: RunLog
    empty: int = 0
    unconverted: int = 0

    @property
    def files(self) -> int:
        return len(self.items)

    @property
    def suggested_names(self) -> list[str]:
        return [item.suggested_name for item in self.items]

    @property
    def rows(self) -> int:
        return sum(len(frame) for frames in self.parts.values() for frame in frames)


def run_cut(
    source: Path,
    rows_per_file: int | None = None,
    selected: Collection[str] | None = None,
    *,
    parts: int | None = None,
    sort_plan: Mapping[str, Sequence[SortKey]] | None = None,
    progress: ProgressReporter | NullReporter | None = None,
) -> CutOutcome:
    """Recorta as abas escolhidas de ``source``, sem gravar nada.

    Use ``rows_per_file`` para blocos de N linhas ou ``parts`` para dividir cada
    aba em uma quantidade de arquivos; os dois modos não se misturam.
    ``sort_plan`` (``{aba: chaves}``) ordena cada aba listada antes do recorte;
    aba sem chaves fica na ordem original.
    """
    if parts is not None and rows_per_file is not None:
        raise InputError("Informe só linhas por arquivo ou quantidade de arquivos.")
    if parts is None and rows_per_file is None:
        raise InputError("Informe linhas por arquivo ou quantidade de arquivos.")

    reporter = progress or NullReporter()
    log = RunLog().info(f"Arquivo: {source.name}")
    reporter.note(log, f"{source.name}: lendo e limpando planilha")
    sheets = filter_sheets(prepare_workbook(source), selected)
    reporter.note(log, f"{source.name}: planilha carregada · {len(sheets)} aba(s)")
    log.info(f"Tipo detectado: {resolve_suffix(source)}")
    sheets, empty, unconverted = _sort_sheets(sheets, sort_plan or {}, log)

    if parts is not None:
        blocks = split_workbook_by_parts(sheets, parts)
        rule = f"Arquivos por aba: {parts}"
    else:
        blocks = split_workbook(sheets, rows_per_file)
        rule = f"Linhas por arquivo: {rows_per_file}"
    reporter.note(log, f"{source.name}: recortando · {rule}")

    output_dir = default_output_dir(source)
    multiple_sheets = len(blocks) > 1
    items: list[SaveItem] = []

    for sheet_name, frames in blocks.items():
        for number, frame in enumerate(frames, start=1):
            if multiple_sheets:
                base = (
                    f"{source.stem}_{safe_file_part(sheet_name)}_Recorte_{number:03d}"
                )
            else:
                base = f"{source.stem}_Recorte_{number:03d}"
            items.append(
                SaveItem(
                    suggested_name=f"{base}.xlsx",
                    sheets={sheet_name: frame},
                    output_dir=output_dir,
                )
            )

    first_sheet = next(iter(blocks), "")
    preview = {first_sheet: blocks[first_sheet][0]} if first_sheet else {}
    total_rows = sum(len(frame) for frames in blocks.values() for frame in frames)
    reporter.note(log, f"{source.name}: {len(items)} arquivo(s) pronto(s)")

    log.info(f"Abas: {len(blocks)}")
    log.info(f"Linhas: {total_rows}")
    log.info(rule)
    log.success(f"Arquivos prontos: {len(items)}")
    log.extend(f"Pronto para salvar: {item.suggested_name}" for item in items)

    return CutOutcome(
        source=source,
        items=items,
        parts=blocks,
        preview=preview,
        log=log,
        empty=empty,
        unconverted=unconverted,
    )


def sheet_columns(
    sources: Sequence[tuple[Path, Collection[str]]],
) -> dict[tuple[Path, str], list[str]]:
    """Devolve as colunas de cada aba escolhida, sem carregar os dados.

    A UI usa isso para montar as prioridades de ordenação de cada aba.
    """
    columns: dict[tuple[Path, str], list[str]] = {}
    for source, selected in sources:
        for sheet, names in filter_sheets(read_headers(source), selected).items():
            columns[(source, sheet)] = names
    return columns


def _sort_sheets(
    sheets: dict[str, pd.DataFrame],
    plan: Mapping[str, Sequence[SortKey]],
    log: RunLog,
) -> tuple[dict[str, pd.DataFrame], int, int]:
    """Ordena as abas do plano e registra o que ficou no fim."""
    empty = unconverted = 0
    ordered: dict[str, pd.DataFrame] = {}
    for name, frame in sheets.items():
        keys = plan.get(name) or []
        if not keys:
            ordered[name] = frame
            continue
        result = sort_frame(frame, keys)
        ordered[name] = result.frame
        used = [key for key in keys if key.column not in result.missing]
        if used:
            described = "; ".join(key.describe() for key in used)
            log.info(f"Aba {name} ordenada por: {described}")
        if result.missing:
            log.warning(
                f"Aba {name}: coluna(s) não encontrada(s), sem ordenar por elas: "
                f"{', '.join(result.missing)}"
            )
        if result.empty or result.unconverted:
            log.warning(
                f"Aba {name}: {result.empty} vazio(s) e {result.unconverted} "
                "não convertido(s) no fim"
            )
        empty += result.empty
        unconverted += result.unconverted
    return ordered, empty, unconverted
