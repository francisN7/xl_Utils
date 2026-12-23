"""Estado da confirmação de grupos: linhas tiradas e o que mesclar.

Regra pura sobre uma ``GroupsScreen``, sem Flet. Grupos e linhas são
identificados pela posição na tela. Nada daqui vai para log ou ``repr``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from xl_utils.core.plugins.screens import (
    GroupDecision,
    GroupsAnswer,
    GroupsScreen,
    display_text,
)
from xl_utils.core.tools.sort import text_key

# Com menos linhas que isto não há o que mesclar.
MIN_ROWS = 2
# Linhas por página; grupos ficam inteiros, salvo o maior que a página.
PAGE_ROWS = 50

GroupFilter = Literal["all", "merge", "separate"]


@dataclass(frozen=True, slots=True)
class Segment:
    """Trecho de um grupo numa página: linhas ``start`` até antes de ``end``."""

    group: int
    start: int
    end: int


class GroupsState:
    """Uma confirmação em andamento; começa pela sugestão do plugin."""

    def __init__(self, screen: GroupsScreen) -> None:
        self._screen = screen
        self._removed: list[set[int]] = [set() for _ in screen.groups]
        self._merge = [bool(group.merge) for group in screen.groups]
        self._search_texts: dict[int, str] = {}
        self._filter: GroupFilter = "all"
        self._query = ""
        self._page = 0
        self._visible: tuple[int, ...] = ()
        self._pages: list[list[Segment]] = [[]]
        self.refresh()

    @property
    def filter(self) -> GroupFilter:
        return self._filter

    @property
    def query(self) -> str:
        return self._query

    @property
    def visible(self) -> tuple[int, ...]:
        """Grupos que passam no filtro e na busca, em todas as páginas."""
        return self._visible

    @property
    def page(self) -> int:
        """Página atual, a partir de 0."""
        return self._page

    @property
    def page_count(self) -> int:
        return len(self._pages)

    @property
    def page_segments(self) -> tuple[Segment, ...]:
        return tuple(self._pages[self._page])

    def set_filter(self, group_filter: GroupFilter) -> None:
        self._filter = group_filter
        self._page = 0
        self.refresh()

    def search(self, query: str) -> None:
        """Busca em todas as colunas, sem diferenciar acento nem maiúscula."""
        self._query = query
        self._page = 0
        self.refresh()

    def refresh(self) -> None:
        """Refaz os grupos mostrados; marcar um não o tira da vista até aqui."""
        needle = text_key(self._query)
        self._visible = tuple(
            group
            for group in range(len(self._screen.groups))
            if self._matches(group, self._filter)
            and (needle is None or needle in self._search_text(group))
        )
        self._pages = _paginate(
            [(group, len(self._screen.groups[group].rows)) for group in self._visible]
        )
        self.go_to(self._page)

    def go_to(self, page: int) -> None:
        self._page = min(max(page, 0), self.page_count - 1)

    def count(self, group_filter: GroupFilter) -> int:
        """Grupos da tela inteira que passam no filtro, sem contar a busca."""
        groups = range(len(self._screen.groups))
        return sum(self._matches(group, group_filter) for group in groups)

    def set_merge_visible(self, merge: bool) -> None:
        """Marca ou desmarca os grupos mostrados, em todas as páginas."""
        for group in self._visible:
            self.set_merge(group, merge)
        self.refresh()

    def kept(self, group: int) -> tuple[int, ...]:
        """Posições das linhas que continuam no grupo, em ordem."""
        removed = self._removed[group]
        rows = range(len(self._screen.groups[group].rows))
        return tuple(row for row in rows if row not in removed)

    def is_removed(self, group: int, row: int) -> bool:
        return row in self._removed[group]

    def set_removed(self, group: int, row: int, removed: bool) -> None:
        """Tira ou devolve a linha.

        Sobrando menos de ``MIN_ROWS``, o grupo deixa de ser mesclado; devolver
        a linha não remarca.
        """
        if not 0 <= row < len(self._screen.groups[group].rows):
            raise ValueError("linha fora do grupo")
        if removed:
            self._removed[group].add(row)
        else:
            self._removed[group].discard(row)
        if not self.can_merge(group):
            self._merge[group] = False

    def can_merge(self, group: int) -> bool:
        rows = len(self._screen.groups[group].rows)
        return rows - len(self._removed[group]) >= MIN_ROWS

    def merges(self, group: int) -> bool:
        return self._merge[group]

    def set_merge(self, group: int, merge: bool) -> None:
        """Marca o grupo; sem linhas suficientes ele fica desmarcado."""
        self._merge[group] = merge and self.can_merge(group)

    @property
    def merge_count(self) -> int:
        return sum(self._merge)

    @property
    def has_edits(self) -> bool:
        """Há decisão diferente da sugestão do plugin."""
        return any(self._removed) or any(
            merge != bool(group.merge)
            for merge, group in zip(self._merge, self._screen.groups, strict=True)
        )

    def answer(self) -> GroupsAnswer:
        """Uma decisão por grupo, na ordem da tela."""
        return GroupsAnswer(
            tuple(
                GroupDecision(merge, self.kept(group))
                for group, merge in enumerate(self._merge)
            )
        )

    def _matches(self, group: int, group_filter: GroupFilter) -> bool:
        if group_filter == "all":
            return True
        return self._merge[group] == (group_filter == "merge")

    def _search_text(self, group: int) -> str:
        if group not in self._search_texts:
            # A quebra de linha impede o termo de casar entre duas células.
            self._search_texts[group] = "\n".join(
                text_key(display_text(row[column.key], column)) or ""
                for row in self._screen.groups[group].rows
                for column in self._screen.columns
            )
        return self._search_texts[group]


def _paginate(sizes: list[tuple[int, int]]) -> list[list[Segment]]:
    """Páginas de ``PAGE_ROWS`` linhas a partir de ``(grupo, linhas)``."""
    pages: list[list[Segment]] = [[]]
    used = 0
    for group, total in sizes:
        fits = total <= PAGE_ROWS
        if used and (not fits or used + total > PAGE_ROWS):
            pages.append([])
            used = 0
        for start in range(0, total, PAGE_ROWS):
            end = min(start + PAGE_ROWS, total)
            if start:
                pages.append([])
                used = 0
            pages[-1].append(Segment(group, start, end))
            used += end - start
    return pages


__all__ = ["MIN_ROWS", "PAGE_ROWS", "GroupFilter", "GroupsState", "Segment"]
