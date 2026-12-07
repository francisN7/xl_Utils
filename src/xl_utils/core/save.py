"""Resultados em memória e a gravação que acontece depois da escolha.

Entrada: lista de ``SaveItem`` e o destino escolhido pelo usuário.
Saída: lista de ``Path`` realmente gravados, ``None`` no cancelamento ou ``[]``
quando não há item.
Erros: ``SaveError`` quando o destino não pode receber o livro.

Livro com aba acima de ``ROW_LIMIT`` linhas vira vários arquivos
(``Merge_parte1.xlsx``, ``Merge_parte2.xlsx``…): o Excel não aceita aba com mais
de 1.048.576 linhas e o limite redondo deixa margem.

Saída única pelo diálogo grava no caminho escolhido, substituindo o que houver:
o diálogo do sistema já perguntou antes de substituir, e o Flet cria o arquivo
vazio ao confirmar. ``output/``, várias saídas numa pasta e partes nunca
sobrescrevem: ganham ``_001``, ``_002``…
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from xl_utils.core.io import save_workbook

ROW_LIMIT = 1_000_000


class SaveError(Exception):
    """Indica que o destino escolhido não pôde receber o livro."""


@dataclass(frozen=True, slots=True)
class SaveItem:
    """Um livro mantido em memória até o usuário escolher onde salvar."""

    suggested_name: str
    sheets: dict[str, pd.DataFrame]
    output_dir: Path


def save_chosen(
    items: Sequence[SaveItem],
    destination: Path | None,
) -> list[Path] | None:
    """Grava um item no arquivo escolhido ou vários na pasta escolhida.

    ``None`` significa que o usuário cancelou o diálogo nativo: nada é escrito.
    Com vários itens, o destino precisa ser uma pasta; um arquivo existente é
    recusado com ``SaveError`` em vez de virar uma pasta com nome de arquivo.
    Com um item, o arquivo escolhido é substituído (o diálogo já confirmou);
    o arquivo vazio que o seletor deixa e que não recebeu o livro (partes,
    nome sem ``.xlsx``) é apagado. Com vários itens, nada é sobrescrito. Os
    caminhos retornados são os reais, já com sufixo numérico quando necessário.
    """
    items = list(items)
    if destination is None:
        return None
    if not items:
        return []

    if len(items) == 1:
        written = save_item(items[0], xlsx_path(destination), overwrite=True)
        _drop_empty_placeholder(destination, written)
        return written

    if destination.exists() and not destination.is_dir():
        raise SaveError(
            f"Escolha uma pasta para salvar {len(items)} arquivos: "
            f"{destination.name} é um arquivo."
        )
    return [
        path
        for item in items
        for path in save_item(item, destination / item.suggested_name)
    ]


def save_to_output(items: Sequence[SaveItem]) -> list[Path]:
    """Grava cada item na pasta ``output/`` da própria origem."""
    return [
        path
        for item in items
        for path in save_item(item, item.output_dir / item.suggested_name)
    ]


def save_item(
    item: SaveItem,
    destination: Path,
    *,
    overwrite: bool = False,
) -> list[Path]:
    """Grava um item e devolve os caminhos reais.

    Acima de ``ROW_LIMIT`` linhas o item sai em partes, uma por arquivo, sempre
    com nome livre. ``overwrite`` só vale para o arquivo único: substitui o
    destino em vez de desviar para ``_001``.
    """
    parts = split_item(item)
    stem = xlsx_path(destination).stem
    written: list[Path] = []
    for index, part in enumerate(parts):
        name = _part_stem(stem, index) if len(parts) > 1 else stem
        target = destination.with_name(f"{name}.xlsx")
        try:
            written.append(
                save_workbook(
                    part.sheets,
                    target,
                    overwrite=overwrite and len(parts) == 1,
                )
            )
        except Exception as error:  # noqa: BLE001 - uma falha tipada para a UI
            raise SaveError(
                f"Não foi possível salvar {target.name}: {error}"
            ) from error
    return written


def split_item(item: SaveItem, limit: int | None = None) -> list[SaveItem]:
    """Divide o item em partes de até ``limit`` linhas por aba.

    Sem aba acima do limite, devolve o próprio item. Cada parte leva o
    cabeçalho e o trecho correspondente de cada aba; aba que acaba antes fica
    só nas primeiras partes. Os nomes ganham ``_parte1``, ``_parte2``…
    """
    limit = limit or ROW_LIMIT
    longest = max((len(frame) for frame in item.sheets.values()), default=0)
    if longest <= limit:
        return [item]
    name = Path(item.suggested_name)
    total = math.ceil(longest / limit)
    suffix = name.suffix or ".xlsx"
    parts: list[SaveItem] = []
    for index in range(total):
        start = index * limit
        sheets = {
            sheet: frame.iloc[start : start + limit]
            for sheet, frame in item.sheets.items()
            if index == 0 or len(frame) > start
        }
        parts.append(
            SaveItem(
                suggested_name=_part_stem(name.stem, index) + suffix,
                sheets=sheets,
                output_dir=item.output_dir,
            )
        )
    return parts


def xlsx_path(path: Path) -> Path:
    """Garante a extensão ``.xlsx`` sem cortar pontos do nome.

    ``Agenda v1.2`` vira ``Agenda v1.2.xlsx`` (``with_suffix`` perderia o
    ``.2``); ``saida.XLSX`` fica como ``saida.xlsx``.
    """
    if path.suffix.lower() == ".xlsx":
        return path.with_suffix(".xlsx")
    return path.with_name(f"{path.name}.xlsx")


def _drop_empty_placeholder(chosen: Path, written: Sequence[Path]) -> None:
    """Apaga o arquivo vazio que o seletor criou e que não recebeu o livro.

    Arquivo com conteúdo nunca é apagado.
    """
    if chosen in written or not chosen.is_file():
        return
    if chosen.stat().st_size == 0:
        chosen.unlink(missing_ok=True)


def _part_stem(stem: str, index: int) -> str:
    """Nome da parte ``index`` (base 0): ``Merge`` vira ``Merge_parte1``."""
    return f"{stem}_parte{index + 1}"
