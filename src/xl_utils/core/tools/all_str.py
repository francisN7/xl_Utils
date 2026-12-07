"""Pipeline compartilhado: ler tudo como texto e remover emojis.

Entrada: caminho de uma planilha.
Saída: ``{nome_da_aba: DataFrame}`` já limpo.
Erros: ``WorkbookReadError`` quando a leitura normal (e, no CSV, o reparo)
falha.
"""

from pathlib import Path

import pandas as pd

from xl_utils.core.io import _read_csv_loose, read_workbook
from xl_utils.core.mime import resolve_suffix
from xl_utils.core.text import remove_emojis


class WorkbookReadError(Exception):
    """Indica que o livro não pôde ser lido nem após a tentativa de reparo."""


def prepare_workbook(path: Path) -> dict[str, pd.DataFrame]:
    """Lê todas as abas como texto e remove emojis, mantendo quebras de linha.

    O arquivo original nunca é modificado. Quando a leitura normal de um CSV
    falha, um leitor mais tolerante é tentado uma vez; qualquer outra falha
    vira ``WorkbookReadError`` com a causa original.
    """
    try:
        sheets = read_workbook(path, dtype=str)
    except Exception as error:  # noqa: BLE001 - qualquer falha ganha um retry
        sheets = _read_with_repair(path, error)

    return {name: frame.map(remove_emojis) for name, frame in sheets.items()}


def _read_with_repair(
    path: Path,
    original: Exception,
) -> dict[str, pd.DataFrame]:
    """Tenta o leitor alternativo do CSV ou falha com uma mensagem tipada.

    Só o CSV tem uma leitura de fato diferente (encodings e separador inferido
    linha a linha). No xlsx, o openpyxl somente leitura já é o padrão do
    pandas; no HTML, o pandas já tenta lxml e bs4; o ``.xls`` só tem o
    calamine. Repetir a mesma leitura só dobraria o tempo da falha.
    """
    suffix = resolve_suffix(path)
    if suffix != ".csv":
        detail = (
            " (o formato .xls não tem leitor alternativo)." if suffix == ".xls" else ""
        )
        raise WorkbookReadError(
            f"Não foi possível ler {path.name}: {original}{detail}"
        ) from original

    try:
        return {"Planilha1": _read_csv_loose(path, dtype=str, nrows=None)}
    except Exception as error:  # noqa: BLE001 - devolve uma falha única e clara
        raise WorkbookReadError(
            f"Não foi possível ler {path.name}: {original}"
        ) from error
