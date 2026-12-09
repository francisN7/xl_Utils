"""Ordenação pura de planilha por colunas, com chave derivada por tipo.

Entrada: DataFrame (lido como texto pelo ``all_str``) e até N chaves, cada uma
com coluna, tipo de comparação e sentido.
Saída: ``SortResult`` com as mesmas linhas reordenadas (valores intactos) e as
contagens de vazios e não convertidos, que vão para o fim nos dois sentidos.
Erros: nenhum; coluna ausente é listada em ``missing`` e ignorada.
"""

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

import pandas as pd


class SortKind(StrEnum):
    """Como comparar os valores de uma coluna."""

    TEXT = "text"
    NUMBER = "number"
    DATE_BR = "date_br"
    DATE_US = "date_us"


SORT_KIND_LABELS: dict[SortKind, str] = {
    SortKind.TEXT: "Texto",
    SortKind.NUMBER: "Número",
    SortKind.DATE_BR: "Data (dd/mm/aaaa)",
    SortKind.DATE_US: "Data (mm/dd/aaaa)",
}


@dataclass(frozen=True, slots=True)
class SortKey:
    """Uma prioridade de ordenação."""

    column: str
    kind: SortKind = SortKind.TEXT
    descending: bool = False

    def describe(self) -> str:
        direction = "decrescente" if self.descending else "crescente"
        return f"{self.column} ({SORT_KIND_LABELS[self.kind]}, {direction})"


@dataclass(frozen=True, slots=True)
class SortResult:
    """Frame reordenado e o que ficou no fim por não ter chave."""

    frame: pd.DataFrame
    empty: int = 0
    unconverted: int = 0
    missing: list[str] = field(default_factory=list)


# O sinal pode vir antes do símbolo: ``-R$ 10,00`` vale ``R$ -10,00``.
_CURRENCY = re.compile(r"^([+-]?)\s*R\$")
_THOUSANDS_DOT = re.compile(r"^\d{1,3}(\.\d{3})+$")
_NUMBER = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")
# A hora zerada é como o pipeline escreve a data nativa do Excel; outra hora
# continua recusada (ADR 0038, adendo da S41a).
_ISO_DATE = re.compile(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?: 00:00:00)?$")
_SHORT_DATE = re.compile(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})$")


def is_empty(value: object) -> bool:
    """Célula vazia: ``NaN``/``None`` ou só espaços."""
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    return isinstance(value, str) and not value.strip()


def text_key(value: object) -> str | None:
    """Texto sem diferença de maiúsculas nem acentos; vazio vira ``None``."""
    if is_empty(value):
        return None
    decomposed = unicodedata.normalize("NFKD", str(value).strip())
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return plain.casefold()


def parse_number(value: object) -> float | None:
    """Lê ``1.234,56``, ``1234,56``, ``1234.56`` e ``1,234.56``.

    Com ponto e vírgula, o último é o decimal. Só vírgula: decimal. Só ponto
    no formato de milhar (``1.234``, ``12.345.678``): milhar, como no Brasil.
    """
    if is_empty(value):
        return None
    text = _CURRENCY.sub(r"\1", str(value).strip()).replace(" ", "").replace("\xa0", "")
    sign = ""
    if text[:1] in "+-":
        sign, text = text[0], text[1:]
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        if text.count(",") > 1:
            return None
        text = text.replace(",", ".")
    elif _THOUSANDS_DOT.match(text):
        text = text.replace(".", "")
    text = sign + text
    if not _NUMBER.match(text):
        return None
    return float(text)


def _full_year(raw: str) -> int:
    year = int(raw)
    if len(raw) == 2:
        return year + (2000 if year <= 68 else 1900)
    return year


def parse_date(value: object, kind: SortKind) -> date | None:
    """Lê data BR (``dd/mm/aaaa``) ou EUA (``mm/dd/aaaa``); ISO vale nas duas.

    Ano com 2 dígitos: 00–68 viram 2000, 69–99 viram 1900. Separador ``/``,
    ``-`` ou ``.``. Hora junto ou data impossível (31/02) não convertem; a
    exceção é ``aaaa-mm-dd 00:00:00``, a data nativa do Excel após o pipeline.
    """
    if is_empty(value):
        return None
    text = str(value).strip()
    try:
        if match := _ISO_DATE.match(text):
            year, month, day = (int(part) for part in match.groups())
            return date(year, month, day)
        if match := _SHORT_DATE.match(text):
            first, second, year = match.groups()
            if kind is SortKind.DATE_US:
                month, day = int(first), int(second)
            else:
                day, month = int(first), int(second)
            return date(_full_year(year), month, day)
    except ValueError:
        return None
    return None


def derive_key(value: object, kind: SortKind) -> object | None:
    """Chave de comparação de ``value``; ``None`` quando não há chave."""
    match kind:
        case SortKind.NUMBER:
            return parse_number(value)
        case SortKind.DATE_BR | SortKind.DATE_US:
            return parse_date(value, kind)
        case _:
            return text_key(value)


def sort_frame(frame: pd.DataFrame, keys: Sequence[SortKey]) -> SortResult:
    """Ordena ``frame`` por ``keys`` em ordem de prioridade, de forma estável.

    Os valores gravados não mudam: só a ordem das linhas. Em cada chave,
    vazios e não convertidos vão para o fim (nos dois sentidos) e empates
    mantêm a ordem original. ``empty``/``unconverted`` contam linhas que
    ficaram sem chave em ao menos uma coluna usada (sem contar duas vezes).
    """
    usable = [key for key in keys if key.column in frame.columns]
    missing = [key.column for key in keys if key.column not in frame.columns]
    if not usable or len(frame) == 0:
        return SortResult(frame=frame, missing=missing)

    helpers: dict[str, list[object]] = {}
    empty_rows: set[int] = set()
    unconverted_rows: set[int] = set()
    for index, key in enumerate(usable):
        values = frame[key.column].tolist()
        derived = [derive_key(value, key.kind) for value in values]
        for row, (raw, result) in enumerate(zip(values, derived, strict=True)):
            if result is None:
                (empty_rows if is_empty(raw) else unconverted_rows).add(row)
        valid = sorted(
            {item for item in derived if item is not None}  # pyright: ignore[reportArgumentType]  # chaves comparáveis
        )
        rank = {item: position for position, item in enumerate(valid)}
        helpers[f"invalid_{index}"] = [int(item is None) for item in derived]
        helpers[f"rank_{index}"] = [
            0 if item is None else (-rank[item] if key.descending else rank[item])
            for item in derived
        ]

    order = pd.DataFrame(helpers)
    order["position"] = range(len(frame))
    order = order.sort_values(list(order.columns), kind="stable")
    return SortResult(
        frame=frame.iloc[order["position"].tolist()],
        empty=len(empty_rows - unconverted_rows),
        unconverted=len(unconverted_rows),
        missing=missing,
    )
