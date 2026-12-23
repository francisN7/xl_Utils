"""Telas que um plugin pede no meio do ``run`` e as respostas (ADRs 0042 e 0043).

As telas prontas são só dados validados, que o host desenha; na área livre
(``custom_screen``) o plugin desenha o miolo. Os valores de célula nunca
entram em mensagem de erro nem em ``repr``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Literal

from xl_utils.core.plugins.custom_screen import CustomAnswer, CustomScreen
from xl_utils.core.plugins.errors import PluginError
from xl_utils.core.text import cell_text

FieldKind = Literal["text", "int", "bool", "choice"]
ColumnKind = Literal["text", "bool", "choice"]
Row = Mapping[str, object]

_FIELD_KINDS = ("text", "int", "bool", "choice")
_COLUMN_KINDS = ("text", "bool", "choice")


@dataclass(frozen=True, slots=True)
class FormField:
    """Um campo do formulário.

    Uma lista de colunas da planilha é um ``choice`` com os nomes em
    ``choices``; ``multiple`` deixa escolher mais de uma (ao menos uma).
    """

    key: str
    label: str
    kind: FieldKind = "text"
    choices: tuple[str, ...] = field(default=(), repr=False)
    multiple: bool = False
    default: str | int | bool | tuple[str, ...] | None = field(default=None, repr=False)
    help: str = ""

    def __post_init__(self) -> None:
        _require_text(self.key, "campo sem 'key'")
        _require_text(self.label, f"campo '{self.key}' sem 'label'")
        if self.kind not in _FIELD_KINDS:
            raise _screen_error(f"campo '{self.key}': tipo desconhecido")
        object.__setattr__(self, "choices", tuple(self.choices))
        _check_choices(self.kind, self.choices, f"campo '{self.key}'")
        if self.multiple and self.kind != "choice":
            raise _screen_error(f"campo '{self.key}': 'multiple' só vale em 'choice'")
        if isinstance(self.default, list):
            object.__setattr__(self, "default", tuple(self.default))
        if self.default is not None and not _field_accepts(self, self.default):
            raise _screen_error(f"campo '{self.key}': 'default' não serve no campo")


@dataclass(frozen=True, slots=True)
class Column:
    """Coluna de uma tabela; só as ``editable`` voltam alteradas."""

    key: str
    label: str
    kind: ColumnKind = "text"
    editable: bool = False
    choices: tuple[str, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        _require_text(self.key, "coluna sem 'key'")
        _require_text(self.label, f"coluna '{self.key}' sem 'label'")
        if self.kind not in _COLUMN_KINDS:
            raise _screen_error(f"coluna '{self.key}': tipo desconhecido")
        object.__setattr__(self, "choices", tuple(self.choices))
        _check_choices(self.kind, self.choices, f"coluna '{self.key}'")


@dataclass(frozen=True, slots=True)
class FormScreen:
    """Formulário com campos montados durante a execução."""

    title: str
    fields: tuple[FormField, ...]
    message: str = ""

    def __post_init__(self) -> None:
        _require_text(self.title, "tela sem 'title'")
        object.__setattr__(self, "fields", tuple(self.fields))
        _check_keys([item.key for item in self.fields], "campo")


@dataclass(frozen=True, slots=True)
class ReviewScreen:
    """Tabela para revisar; cada linha tem exatamente as chaves das colunas.

    ``pending`` é ``(coluna, valor)`` e marca as linhas que ainda pedem atenção:
    a coluna é um ``choice`` editável e o valor está nas ``choices``.
    """

    title: str
    columns: tuple[Column, ...]
    rows: tuple[Row, ...] = field(repr=False)
    message: str = ""
    pending: tuple[str, str] | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        _require_text(self.title, "tela sem 'title'")
        object.__setattr__(self, "columns", tuple(self.columns))
        _check_keys([column.key for column in self.columns], "coluna")
        object.__setattr__(self, "rows", _copy_rows(self.rows))
        _check_rows(self.columns, self.rows, "linha")
        if self.pending is not None:
            object.__setattr__(self, "pending", _checked_pending(self))


@dataclass(frozen=True, slots=True)
class Group:
    """Linhas candidatas a duplicidade; ``merge`` é a sugestão do plugin."""

    rows: tuple[Row, ...] = field(repr=False)
    merge: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "rows", _copy_rows(self.rows))


@dataclass(frozen=True, slots=True)
class GroupsScreen:
    """Confirmação de grupos; as colunas são só de leitura."""

    title: str
    columns: tuple[Column, ...]
    groups: tuple[Group, ...]
    message: str = ""

    def __post_init__(self) -> None:
        _require_text(self.title, "tela sem 'title'")
        object.__setattr__(self, "columns", tuple(self.columns))
        _check_keys([column.key for column in self.columns], "coluna")
        if any(column.editable for column in self.columns):
            raise _screen_error("a confirmação de grupos não edita colunas")
        object.__setattr__(self, "groups", tuple(self.groups))
        for number, group in enumerate(self.groups, start=1):
            if len(group.rows) < 2:
                raise _screen_error(f"grupo {number}: precisa de ao menos 2 linhas")
            _check_rows(self.columns, group.rows, f"grupo {number}, linha")


@dataclass(frozen=True, slots=True)
class FormAnswer:
    """Valor de cada campo; escolha múltipla vem como tupla."""

    values: Mapping[str, object] = field(repr=False)

    def __post_init__(self) -> None:
        values = {
            key: tuple(value) if isinstance(value, list) else value
            for key, value in self.values.items()
        }
        object.__setattr__(self, "values", MappingProxyType(values))


@dataclass(frozen=True, slots=True)
class ReviewAnswer:
    """Todas as linhas, na ordem original, com as edições."""

    rows: tuple[Row, ...] = field(repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "rows", _copy_rows(self.rows))


@dataclass(frozen=True, slots=True)
class GroupDecision:
    """Decisão de um grupo.

    ``rows`` são as posições (a partir de 0) das linhas que continuam no grupo.
    """

    merge: bool
    rows: tuple[int, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "rows", tuple(self.rows))


@dataclass(frozen=True, slots=True)
class GroupsAnswer:
    """Uma decisão por grupo, na ordem da tela."""

    decisions: tuple[GroupDecision, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "decisions", tuple(self.decisions))


Screen = FormScreen | ReviewScreen | GroupsScreen | CustomScreen
Answer = FormAnswer | ReviewAnswer | GroupsAnswer | CustomAnswer


def display_text(value: object, column: Column) -> str:
    """O texto que a tabela mostra; a busca usa o mesmo."""
    text = cell_text(value)
    if column.kind == "bool" and text:
        return "Sim" if value else "Não"
    return text


def check_answer(screen: Screen, answer: object) -> None:
    """Falha com ``answer_invalid`` se a resposta não serve para a tela."""
    if isinstance(screen, FormScreen) and isinstance(answer, FormAnswer):
        _check_form(screen, answer)
    elif isinstance(screen, ReviewScreen) and isinstance(answer, ReviewAnswer):
        _check_review(screen, answer)
    elif isinstance(screen, GroupsScreen) and isinstance(answer, GroupsAnswer):
        _check_groups(screen, answer)
    elif isinstance(screen, CustomScreen) and isinstance(answer, CustomAnswer):
        return  # o conteúdo é do plugin: ``read`` já o validou
    else:
        raise _answer_error("o tipo da resposta não é o da tela")


def _check_form(screen: FormScreen, answer: FormAnswer) -> None:
    if set(answer.values) != {item.key for item in screen.fields}:
        raise _answer_error("os campos da resposta não são os do formulário")
    for item in screen.fields:
        if not _field_accepts(item, answer.values[item.key]):
            raise _answer_error(f"campo '{item.key}': valor não aceito")


def _check_review(screen: ReviewScreen, answer: ReviewAnswer) -> None:
    if len(answer.rows) != len(screen.rows):
        raise _answer_error("a resposta deve trazer todas as linhas da tela")
    pairs = zip(screen.rows, answer.rows, strict=True)
    for number, (before, after) in enumerate(pairs, start=1):
        if set(after) != set(before):
            raise _answer_error(f"linha {number}: colunas diferentes das da tela")
        for column in screen.columns:
            old, new = before[column.key], after[column.key]
            if _unchanged(old, new):
                continue
            if not column.editable or not _column_accepts(column, new):
                raise _answer_error(
                    f"linha {number}, coluna '{column.key}': mudança não aceita"
                )


def _check_groups(screen: GroupsScreen, answer: GroupsAnswer) -> None:
    if len(answer.decisions) != len(screen.groups):
        raise _answer_error("a resposta deve decidir todos os grupos")
    pairs = zip(screen.groups, answer.decisions, strict=True)
    for number, (group, decision) in enumerate(pairs, start=1):
        positions = decision.rows
        if len(set(positions)) != len(positions) or not all(
            type(position) is int and 0 <= position < len(group.rows)
            for position in positions
        ):
            raise _answer_error(f"grupo {number}: posição de linha inválida")
        if type(decision.merge) is not bool:
            raise _answer_error(f"grupo {number}: 'merge' deve ser booleano")
        if decision.merge and len(positions) < 2:
            raise _answer_error(f"grupo {number}: mesclar exige ao menos 2 linhas")


def _field_accepts(item: FormField, value: object) -> bool:
    if item.kind == "int":
        return type(value) is int
    if item.kind == "bool":
        return type(value) is bool
    if item.kind == "text":
        return isinstance(value, str)
    if not item.multiple:
        return isinstance(value, str) and value in item.choices
    return (
        isinstance(value, tuple)
        and bool(value)
        and all(isinstance(part, str) and part in item.choices for part in value)
        and len(set(value)) == len(value)
    )


def _checked_pending(screen: ReviewScreen) -> tuple[str, str]:
    match screen.pending:
        case (str(key), str(value)):
            for column in screen.columns:
                if column.key == key and column.editable and value in column.choices:
                    return key, value
    # Sem citar o valor: ele pode vir de uma célula.
    raise _screen_error(
        "'pending' deve ser (coluna 'choice' editável, valor das 'choices')"
    )


def _column_accepts(column: Column, value: object) -> bool:
    if column.kind == "bool":
        return type(value) is bool
    if column.kind == "text":
        return isinstance(value, str)
    return isinstance(value, str) and value in column.choices


def _unchanged(old: object, new: object) -> bool:
    # ``is`` primeiro: NaN e pd.NA não são iguais a si mesmos com ``==``.
    if old is new:
        return True
    try:
        return type(old) is type(new) and bool(old == new)
    except TypeError, ValueError:  # ex.: arrays, sem um único booleano
        return False


def _copy_rows(rows: Sequence[Row]) -> tuple[Row, ...]:
    return tuple(MappingProxyType(dict(row)) for row in rows)


def _check_rows(columns: tuple[Column, ...], rows: tuple[Row, ...], where: str) -> None:
    keys = {column.key for column in columns}
    for number, row in enumerate(rows, start=1):
        if set(row) != keys:
            raise _screen_error(f"{where} {number}: chaves diferentes das colunas")
        for column in columns:
            if column.editable and not _column_accepts(column, row[column.key]):
                raise _screen_error(
                    f"{where} {number}, coluna '{column.key}': "
                    "valor não serve para o tipo editável"
                )


def _check_keys(keys: list[str], what: str) -> None:
    if not keys:
        raise _screen_error(f"a tela precisa de ao menos um {what}")
    if len(set(keys)) != len(keys):
        raise _screen_error(f"'key' de {what} repetida")


def _check_choices(kind: str, choices: tuple[str, ...], where: str) -> None:
    if kind != "choice":
        if choices:
            raise _screen_error(f"{where}: 'choices' só vale em 'choice'")
        return
    if not choices or not all(isinstance(choice, str) for choice in choices):
        raise _screen_error(f"{where}: 'choice' precisa de 'choices' em texto")


def _require_text(value: object, message: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise _screen_error(message)


def _screen_error(message: str) -> PluginError:
    return PluginError("screen_invalid", f"Tela inválida: {message}.")


def _answer_error(message: str) -> PluginError:
    return PluginError("answer_invalid", f"Resposta inválida: {message}.")
