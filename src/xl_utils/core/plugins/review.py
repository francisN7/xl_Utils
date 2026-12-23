"""Estado da tela de revisão: edições, filtro, busca, seleção e páginas.

Regra pura sobre uma ``ReviewScreen``, sem Flet. As linhas são identificadas
pela posição na tela, que nunca muda. Nada daqui vai para log ou ``repr``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from xl_utils.core.plugins.screens import (
    Column,
    ReviewAnswer,
    ReviewScreen,
    display_text,
)
from xl_utils.core.text import cell_text
from xl_utils.core.tools.sort import text_key

PAGE_SIZE = 50


@dataclass(frozen=True, slots=True)
class RowFilter:
    """O que a tabela mostra.

    ``choice`` é a coluna de ação igual a ``value``; ``empty``, algum texto
    editável em branco; ``edited``, linhas com valor diferente do original.
    """

    kind: Literal["all", "choice", "empty", "edited"] = "all"
    value: str = ""


ALL_ROWS = RowFilter()


class ReviewState:
    """Uma revisão em andamento.

    As linhas mostradas só são refeitas ao filtrar, buscar, aplicar em lote ou
    em ``refresh``: editar uma célula não tira a linha da vista.
    """

    def __init__(self, screen: ReviewScreen) -> None:
        self._screen = screen
        self._edits: dict[int, dict[str, object]] = {}
        self._search_texts: dict[int, str] = {}
        self._selected: set[int] = set()
        self._query = ""
        self._page = 0
        self.action_column: Column | None = _action_column(screen)
        self.pending_filter: RowFilter | None = (
            RowFilter("choice", screen.pending[1]) if screen.pending else None
        )
        self._filter = ALL_ROWS
        if self.pending_filter and self.count(self.pending_filter):
            self._filter = self.pending_filter
        self._visible: list[int] = []
        self.refresh()

    @property
    def filter(self) -> RowFilter:
        return self._filter

    @property
    def query(self) -> str:
        return self._query

    @property
    def page(self) -> int:
        """Página atual, a partir de 0."""
        return self._page

    @property
    def page_count(self) -> int:
        return max(1, -(-len(self._visible) // PAGE_SIZE))

    @property
    def visible(self) -> tuple[int, ...]:
        """Linhas que passam no filtro e na busca, em todas as páginas."""
        return tuple(self._visible)

    @property
    def page_rows(self) -> tuple[int, ...]:
        start = self._page * PAGE_SIZE
        return tuple(self._visible[start : start + PAGE_SIZE])

    @property
    def selected(self) -> frozenset[int]:
        return frozenset(self._selected)

    @property
    def has_edits(self) -> bool:
        return bool(self._edits)

    def value(self, row: int, key: str) -> object:
        edits = self._edits.get(row, {})
        return edits[key] if key in edits else self._screen.rows[row][key]

    def is_edited(self, row: int) -> bool:
        return row in self._edits

    def set_value(self, row: int, key: str, value: object) -> None:
        """Grava uma célula editável; voltar ao original desfaz a edição."""
        if not any(c.key == key and c.editable for c in self._screen.columns):
            raise ValueError("coluna não editável")
        edits = self._edits.pop(row, {})
        if value == self._screen.rows[row][key]:
            edits.pop(key, None)
        else:
            edits[key] = value
        if edits:
            self._edits[row] = edits
        self._search_texts.pop(row, None)

    def set_filter(self, row_filter: RowFilter) -> None:
        self._filter = row_filter
        self._page = 0
        self.refresh()

    def search(self, query: str) -> None:
        """Busca em todas as colunas, sem diferenciar acento nem maiúscula."""
        self._query = query
        self._page = 0
        self.refresh()

    def refresh(self) -> None:
        """Refaz as linhas mostradas, mantendo a página se ela ainda existir."""
        needle = text_key(self._query)
        self._visible = [
            row
            for row in range(len(self._screen.rows))
            if self._matches(row, self._filter)
            and (needle is None or needle in self._search_text(row))
        ]
        self.go_to(self._page)

    def go_to(self, page: int) -> None:
        self._page = min(max(page, 0), self.page_count - 1)

    def count(self, row_filter: RowFilter) -> int:
        """Linhas da tela inteira que passam no filtro, sem contar a busca."""
        rows = range(len(self._screen.rows))
        return sum(self._matches(row, row_filter) for row in rows)

    def select(self, row: int, selected: bool) -> None:
        """Marca a linha para o lote; sem coluna de ação não há seleção."""
        if selected and self.action_column:
            self._selected.add(row)
        else:
            self._selected.discard(row)

    def select_visible(self) -> None:
        """Soma à seleção as linhas do filtro e da busca, em todas as páginas."""
        if self.action_column:
            self._selected.update(self._visible)

    def clear_selection(self) -> None:
        self._selected.clear()

    def apply_to_selected(self, choice: str) -> None:
        """Grava a escolha na coluna de ação das selecionadas e limpa a seleção."""
        column = self.action_column
        if column is None or choice not in column.choices:
            raise ValueError("escolha sem coluna de ação")
        for row in self._selected:
            self.set_value(row, column.key, choice)
        self._selected.clear()
        self.refresh()

    def answer(self) -> ReviewAnswer:
        """Todas as linhas, na ordem da tela, só com as edições trocadas."""
        rows = (
            {**row, **self._edits[index]} if index in self._edits else row
            for index, row in enumerate(self._screen.rows)
        )
        return ReviewAnswer(tuple(rows))

    def _matches(self, row: int, row_filter: RowFilter) -> bool:
        if row_filter.kind == "choice":
            column = self.action_column
            return (
                column is not None and self.value(row, column.key) == row_filter.value
            )
        if row_filter.kind == "empty":
            return any(
                not cell_text(self.value(row, column.key)).strip()
                for column in self._screen.columns
                if column.kind == "text" and column.editable
            )
        if row_filter.kind == "edited":
            return self.is_edited(row)
        return True

    def _search_text(self, row: int) -> str:
        if row not in self._search_texts:
            # A quebra de linha impede o termo de casar entre duas colunas.
            self._search_texts[row] = "\n".join(
                text_key(display_text(self.value(row, column.key), column)) or ""
                for column in self._screen.columns
            )
        return self._search_texts[row]


def _action_column(screen: ReviewScreen) -> Column | None:
    if screen.pending:
        return next(c for c in screen.columns if c.key == screen.pending[0])
    return next((c for c in screen.columns if c.kind == "choice" and c.editable), None)
