"""Exemplo das três telas: formulário, revisão e confirmação de grupos.

Se o usuário cancelar uma tela, ``ask`` levanta ``AskCancelled``; o exemplo deixa
a exceção subir e o app encerra a execução sem resultado.
"""

import unicodedata

import pandas as pd

from xl_utils.shared.plugins.api import (
    Column,
    FormField,
    FormScreen,
    Group,
    GroupsScreen,
    PluginRequest,
    PluginResult,
    ReviewScreen,
)

ACCEPT, REVIEW, KEEP = "Aceitar", "Revisar", "Manter original"
# Colunas da planilha mostradas ao lado do nome, na tela de grupos.
EXTRA_COLUMNS = 3


def run(request: PluginRequest) -> PluginResult:
    """Limpa os nomes da coluna escolhida e junta as linhas repetidas."""
    if not request.files:
        return PluginResult(message="Escolha uma planilha.")
    sheets = request.reader.read(request.files[0])
    frame = next(iter(sheets.values())).reset_index(drop=True)
    if frame.empty:
        return PluginResult(message="A planilha não tem linhas.")
    frame.columns = [str(column) for column in frame.columns]

    column = _ask_column(request, list(frame.columns))
    names = _review_names(request, [_text(value) for value in frame[column]])
    result = frame.copy()
    result[column] = names
    dropped = _ask_groups(request, result, column)
    result = result.drop(index=dropped).reset_index(drop=True)
    summary = f"{_count(len(result))} linha(s); {_count(len(dropped))} mesclada(s)"
    request.log.info(summary)
    return PluginResult(frames={"resultado": result}, message=summary)


def _ask_column(request: PluginRequest, columns: list[str]) -> str:
    field = FormField("coluna", "Coluna com o nome", "choice", choices=tuple(columns))
    answer = request.ui.ask(FormScreen("O que conferir", (field,)))
    return str(answer.values["coluna"])


def _review_names(request: PluginRequest, originals: list[str]) -> list[str]:
    """Propõe o nome limpo; o que mudou fica pendente."""
    rows = []
    for original in originals:
        clean = _clean(original)
        action = ACCEPT if clean == original else REVIEW
        rows.append({"original": original, "nome": clean, "acao": action})
    screen = ReviewScreen(
        "Revisar nomes",
        (
            Column("original", "Original"),
            Column("nome", "Nome", editable=True),
            Column(
                "acao",
                "Ação",
                "choice",
                editable=True,
                choices=(ACCEPT, REVIEW, KEEP),
            ),
        ),
        tuple(rows),
        message="Ajuste o que precisar. Os nomes pendentes aparecem primeiro.",
        pending=("acao", REVIEW),
    )
    answer = request.ui.ask(screen)
    return [
        str(row["original"] if row["acao"] == KEEP else row["nome"])
        for row in answer.rows
    ]


def _ask_groups(request: PluginRequest, frame: pd.DataFrame, column: str) -> list[int]:
    """Confirma os nomes iguais; devolve as linhas que saem do resultado."""
    found: dict[str, list[int]] = {}
    for index, name in enumerate(frame[column]):
        if key := _key(name):
            found.setdefault(key, []).append(index)
    members = [indexes for indexes in found.values() if len(indexes) > 1]

    others = [c for c in frame.columns if c != column][:EXTRA_COLUMNS]
    shown = [column, *others]
    columns = tuple(Column(f"c{i}", name) for i, name in enumerate(shown))
    values = [frame[name].tolist() for name in shown]
    groups = tuple(
        Group(
            tuple(
                {f"c{i}": _text(values[i][index]) for i in range(len(shown))}
                for index in indexes
            )
        )
        for indexes in members
    )
    answer = request.ui.ask(
        GroupsScreen(
            "Nomes iguais",
            columns,
            groups,
            message="Marque os grupos que são a mesma pessoa ou empresa.",
        )
    )
    dropped: list[int] = []
    for indexes, decision in zip(members, answer.decisions, strict=True):
        if decision.merge:
            # A primeira linha que ficou no grupo representa as outras.
            dropped += [indexes[position] for position in decision.rows[1:]]
    return dropped


def _count(number: int) -> str:
    return f"{number:,}".replace(",", ".")


def _text(value: object) -> str:
    return "" if pd.isna(value) else str(value)


def _clean(name: str) -> str:
    """Tira espaços sobrando e arruma nome todo em maiúsculas ou minúsculas."""
    text = " ".join(name.split())
    return text.title() if text.isupper() or text.islower() else text


def _key(name: str) -> str:
    """Nome sem acento nem maiúscula, para comparar."""
    decomposed = unicodedata.normalize("NFD", name)
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(plain.casefold().split())
