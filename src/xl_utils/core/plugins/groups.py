"""Estado da confirmação de grupos: linhas tiradas e o que mesclar.

Regra pura sobre uma ``GroupsScreen``, sem Flet. Grupos e linhas são
identificados pela posição na tela. Nada daqui vai para log ou ``repr``.
"""

from __future__ import annotations

from xl_utils.core.plugins.screens import GroupDecision, GroupsAnswer, GroupsScreen

# Com menos linhas que isto não há o que mesclar.
MIN_ROWS = 2


class GroupsState:
    """Uma confirmação em andamento; começa pela sugestão do plugin."""

    def __init__(self, screen: GroupsScreen) -> None:
        self._screen = screen
        self._removed: list[set[int]] = [set() for _ in screen.groups]
        self._merge = [bool(group.merge) for group in screen.groups]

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


__all__ = ["MIN_ROWS", "GroupsState"]
