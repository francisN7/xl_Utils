"""Mesclagem pura: concatena abas e rotula a origem de cada linha.

Entrada: sequência ``(arquivo, aba, DataFrame)`` e, opcionalmente, os grupos de
colunas montados na UI.
Saída: um único DataFrame com ``ORIGEM`` e ``LINHA_ORIGEM`` nas duas primeiras
colunas.
Erros: ``ValueError`` para coluna repetida, aba contribuindo duas vezes para a
mesma saída ou ausência de dados.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from xl_utils.core.errors import InputError

SheetEntry = tuple[Path, str, pd.DataFrame]


@dataclass(frozen=True, slots=True)
class ColumnRef:
    """Uma coluna de uma aba de origem."""

    source: Path
    sheet: str
    column: str


@dataclass(frozen=True, slots=True)
class ColumnGroup:
    """Uma coluna de saída, alimentada pelas colunas de origem.

    A ordem dos chips é só visual: o primeiro vira o cabeçalho e cada aba
    contribui com a sua própria coluna, independentemente da posição no grupo.
    """

    columns: tuple[ColumnRef, ...]

    @property
    def header(self) -> str:
        """Devolve o nome escolhido pelo primeiro chip."""
        return self.columns[0].column


def group_by_name(refs: Iterable[ColumnRef]) -> list[ColumnGroup]:
    """Agrupa colunas de mesmo nome, preservando a ordem da primeira aparição."""
    groups: dict[str, list[ColumnRef]] = {}
    for ref in refs:
        groups.setdefault(ref.column, []).append(ref)
    return [ColumnGroup(tuple(columns)) for columns in groups.values()]


def reconcile_groups(
    groups: Iterable[Iterable[ColumnRef]],
    refs: Iterable[ColumnRef],
) -> list[list[ColumnRef]]:
    """Ajusta o alinhamento atual às colunas novas sem desfazer o manual.

    Colunas que sumiram saem (e grupo que ficou vazio também); as que ficam
    mantêm grupo e ordem. Uma coluna nova entra no primeiro grupo com o mesmo
    cabeçalho que ainda não tenha coluna da mesma aba; senão, num grupo novo
    no fim, junto das novas de mesmo nome (como em :func:`group_by_name`).
    """
    present = list(refs)
    wanted = set(present)
    result = [[ref for ref in group if ref in wanted] for group in groups]
    result = [group for group in result if group]
    placed = {ref for group in result for ref in group}
    for ref in present:
        if ref in placed:
            continue
        target = next(
            (
                group
                for group in result
                if group[0].column == ref.column
                and not any(
                    other.source == ref.source and other.sheet == ref.sheet
                    for other in group
                )
            ),
            None,
        )
        if target is None:
            result.append([ref])
        else:
            target.append(ref)
        placed.add(ref)
    return result


def move_column(
    groups: Iterable[Iterable[ColumnRef]],
    ref: ColumnRef,
    target_group: int,
    target_index: int,
) -> list[list[ColumnRef]]:
    """Devolve uma cópia de ``groups`` com ``ref`` na posição de destino.

    A primeira coluna de origem de um grupo define o cabeçalho. Um grupo pode
    ter no máximo uma coluna de cada aba de origem; senão a mesclagem não saberia
    qual valor usar para aquela aba.
    """
    result = [list(group) for group in groups]
    if not 0 <= target_group < len(result):
        raise InputError("Coluna de destino inválida.")

    source_group = next(
        (index for index, group in enumerate(result) if ref in group),
        None,
    )
    if source_group is None:
        raise InputError("A coluna de origem não está no quadro.")

    target = result[target_group]
    if any(
        other != ref and other.source == ref.source and other.sheet == ref.sheet
        for other in target
    ):
        raise InputError("Uma aba só pode contribuir com uma coluna por saída.")

    source_index = result[source_group].index(ref)
    result[source_group].remove(ref)
    # Ao mover dentro do mesmo grupo, remover antes desloca o destino uma
    # posição para a esquerda quando a origem vinha antes dele.
    if source_group == target_group and source_index < target_index:
        target_index -= 1
    target.insert(min(max(target_index, 0), len(target)), ref)
    return result


def merge_sheets(
    entries: Iterable[SheetEntry],
    groups: Iterable[ColumnGroup] | None = None,
) -> pd.DataFrame:
    """Concatena ``entries`` na ordem, com ``ORIGEM`` como primeira coluna.

    Cada entrada é ``(arquivo, aba, frame)``. Abas vazias (sem linhas) são
    descartadas; linhas nunca são removidas. ``groups`` decide as colunas de
    saída: cada grupo vira uma coluna, a primeira coluna de origem dá o nome e
    as demais alimentam a mesma coluna. Reordenar os chips dentro de um grupo
    troca apenas o cabeçalho; os valores de cada aba vêm sempre da coluna
    daquela aba, na ordem das linhas. Sem ``groups``, colunas de mesmo nome
    são agrupadas automaticamente.

    Valores ausentes viram ``pd.NA``; a saída segue a ordem dos grupos.
    ``ORIGEM`` usa ``<stem> - <aba>``. ``LINHA_ORIGEM`` numera as linhas de
    dados do resultado inteiro, com zeros à esquerda na largura do total, para
    preservar a ordenação lexical.
    """
    active = [
        (source, sheet_name, frame)
        for source, sheet_name, frame in entries
        if not frame.empty
    ]
    if not active:
        raise InputError("Nenhuma aba com dados para mesclar.")

    selected = list(groups) if groups is not None else group_by_name(_refs(active))
    active_refs = {
        _key(ColumnRef(source, sheet_name, str(column)))
        for source, sheet_name, frame in active
        for column in frame.columns
    }
    # Grupos que só apontam para abas vazias/ausentes saem do resultado.
    selected = [
        group
        for group in selected
        if any(_key(ref) in active_refs for ref in group.columns)
    ]
    if not selected:
        raise InputError("Nenhuma coluna com dados para mesclar.")
    _validate(selected)
    _reject_stale_refs(selected, active, active_refs)

    headers = _unique_headers(group.header for group in selected)
    total_rows = sum(len(frame) for _, _, frame in active)
    width = len(str(total_rows))
    frames: list[pd.DataFrame] = []
    offset = 0
    for source, sheet_name, frame in active:
        frame = frame.copy(deep=False)
        frame.columns = [str(column) for column in frame.columns]
        origin = f"{source.stem} - {sheet_name}"
        lines = [
            f"{number:0{width}d}"
            for number in range(offset + 1, offset + len(frame) + 1)
        ]
        data: dict[str, object] = {
            "ORIGEM": [origin] * len(frame),
            "LINHA_ORIGEM": lines,
        }
        for header, group in zip(headers, selected, strict=True):
            column = _column_for(group, source, sheet_name)
            data[header] = (
                frame[column].tolist() if column is not None else [pd.NA] * len(frame)
            )
        frames.append(pd.DataFrame(data))
        offset += len(frame)

    return pd.concat(frames, ignore_index=True, sort=False)


def _refs(entries: Iterable[SheetEntry]) -> list[ColumnRef]:
    refs: list[ColumnRef] = []
    for source, sheet_name, frame in entries:
        refs.extend(
            ColumnRef(source, sheet_name, str(column)) for column in frame.columns
        )
    return refs


def _key(ref: ColumnRef) -> tuple[Path, str, str]:
    return (ref.source, ref.sheet, ref.column)


def _column_for(
    group: ColumnGroup,
    source: Path,
    sheet_name: str,
) -> str | None:
    for ref in group.columns:
        if ref.source == source and ref.sheet == sheet_name:
            return ref.column
    return None


def _reject_stale_refs(
    groups: Iterable[ColumnGroup],
    active: Iterable[SheetEntry],
    active_refs: set[tuple[Path, str, str]],
) -> None:
    """Recusa coluna que sumiu de uma aba com dados (arquivo relido)."""
    sheets = {(source, sheet_name) for source, sheet_name, _ in active}
    for group in groups:
        for ref in group.columns:
            if (ref.source, ref.sheet) in sheets and _key(ref) not in active_refs:
                raise InputError(
                    f"A coluna {ref.column!r} não existe mais em "
                    f"{ref.source.stem} - {ref.sheet}; refaça o agrupamento."
                )


def _validate(groups: Iterable[ColumnGroup]) -> None:
    """Recusa coluna repetida e aba que contribui duas vezes para a saída."""
    seen: set[tuple[Path, str, str]] = set()
    for group in groups:
        sheets: set[tuple[Path, str]] = set()
        for ref in group.columns:
            key = _key(ref)
            if key in seen:
                raise InputError(
                    f"A coluna {ref.column!r} aparece em mais de uma coluna de saída."
                )
            seen.add(key)
            sheet = (ref.source, ref.sheet)
            if sheet in sheets:
                raise InputError(
                    f"A aba {ref.sheet!r} contribui com duas colunas para "
                    f"{group.header!r}."
                )
            sheets.add(sheet)


def _unique_headers(names: Iterable[str]) -> list[str]:
    """Desempata cabeçalhos repetidos com ``_2`` e protege os rótulos gerados.

    Se o usuário já tem uma coluna ``ORIGEM`` ou ``LINHA_ORIGEM``, ela vira
    ``<nome>_original`` para não disputar o rótulo com a coluna da mesclagem.
    """
    reserved = {"ORIGEM", "LINHA_ORIGEM"}
    used = set(reserved)
    headers: list[str] = []
    for name in names:
        candidate = f"{name}_original" if name in reserved else name
        if candidate in used:
            counter = 2
            while f"{candidate}_{counter}" in used:
                counter += 1
            candidate = f"{candidate}_{counter}"
        used.add(candidate)
        headers.append(candidate)
    return headers
