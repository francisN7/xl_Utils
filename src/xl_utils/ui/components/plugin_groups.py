"""Confirmação de grupos pedida por um plugin: blocos, busca, filtros e páginas.

Desenha um ``GroupsState`` (ADR 0043, adendo S46). Só os grupos da página viram
controles. Uma ação num grupo refaz só o corpo dele e atualiza a seta e a caixa
no lugar, para não perder o foco.
"""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass

import flet as ft

from xl_utils.core.plugins.groups import GroupFilter, GroupsState, Segment
from xl_utils.core.plugins.screens import (
    Column,
    GroupsAnswer,
    GroupsScreen,
    display_text,
)
from xl_utils.ui import theme
from xl_utils.ui.components.plugin_cells import (
    minimum,
    number,
    read_only,
    row_box,
)

# Área de tabela abaixo da qual cada linha vira um bloco.
BLOCK_WIDTH = 600
SEARCH_DELAY_S = 0.3
_ACTION_WIDTH = 150
_LABEL_WIDTH = 110
_GAP = 8
# Borda e preenchimento do cartão, descontados da largura da tabela.
_CARD_EXTRA = 26
_FILTERS: tuple[tuple[GroupFilter, str], ...] = (
    ("all", "Todos"),
    ("merge", "Para mesclar"),
    ("separate", "Separados"),
)


@dataclass
class _Card:
    """Controles de um grupo da página que mudam sem refazer o cartão."""

    segment: Segment
    arrow: ft.IconButton
    count: ft.Text
    check: ft.Checkbox
    warning: ft.Text
    body: ft.Column


class PluginGroups:
    """Controles da confirmação; ``refresh`` reenvia a tela depois de cada ação."""

    def __init__(
        self,
        screen: GroupsScreen,
        *,
        context: str,
        width: float,
        refresh: Callable[[], None],
        alive: Callable[[], bool],
        on_error: Callable[[str], None],
        on_page: Callable[[], None],
    ) -> None:
        """``context`` é o arquivo, mostrado antes das contagens."""
        self.state = GroupsState(screen)
        self._screen = screen
        self._context = context
        self._width = width
        self._refresh = refresh
        self._alive = alive
        self._on_error = on_error
        self._on_page = on_page
        self._turn = 0
        self._closed: set[int] = set()
        self.cards: dict[int, _Card] = {}
        self.buttons: dict[tuple[int, int], ft.TextButton] = {}
        self.summary = ft.Text("", size=theme.FONT_SM, color=theme.palette.MUTED)
        self.search = ft.TextField(
            hint_text="Buscar nos grupos",
            dense=True,
            text_size=theme.FONT_SM,
            width=260,
            on_change=self._search,
        )
        self.chips = {
            group_filter: ft.OutlinedButton(
                label, on_click=lambda _e, f=group_filter: self.pick_filter(f)
            )
            for group_filter, label in _FILTERS
        }
        self.merge_shown = ft.TextButton(
            "Mesclar todos", on_click=lambda _e: self.merge_visible(True)
        )
        self.split_shown = ft.TextButton(
            "Nenhum", on_click=lambda _e: self.merge_visible(False)
        )
        self.band = ft.Row(
            controls=[
                self.search,
                *self.chips.values(),
                self.merge_shown,
                self.split_shown,
            ],
            spacing=_GAP,
            run_spacing=_GAP,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            visible=bool(screen.groups),
        )
        self.body = ft.Column(
            spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH
        )
        self.previous = ft.IconButton(
            ft.Icons.CHEVRON_LEFT,
            tooltip="Página anterior",
            on_click=lambda _e: self.go_to(self.state.page - 1),
        )
        self.following = ft.IconButton(
            ft.Icons.CHEVRON_RIGHT,
            tooltip="Próxima página",
            on_click=lambda _e: self.go_to(self.state.page + 1),
        )
        self.page_text = ft.Text("", size=theme.FONT_SM)
        self.pager = ft.Row(
            controls=[self.previous, self.page_text, self.following], spacing=_GAP
        )
        self._layout = self._layout_for(width)
        self._build_cards()
        self._update_band()

    @property
    def edited(self) -> bool:
        return self.state.has_edits

    @property
    def continue_label(self) -> str:
        return f"Continuar ({number(self.state.merge_count)} mesclagem(ns))"

    def answer(self) -> GroupsAnswer:
        return self.state.answer()

    def resize(self, width: float) -> bool:
        """Refaz os cartões só se a largura muda o desenho; diz se refez."""
        layout = self._layout_for(width)
        self._width = width
        if layout == self._layout:
            return False
        self._layout = layout
        self._build_cards()
        return True

    def toggle(self, group: int) -> None:
        def flip() -> None:
            self._closed ^= {group}
            self._paint(group)

        self._act(flip)

    def set_merge(self, group: int, merge: bool) -> None:
        def mark() -> None:
            self.state.set_merge(group, merge)
            self._paint(group, rows=False)

        self._act(mark)

    def set_removed(self, group: int, row: int, removed: bool) -> None:
        def mark() -> None:
            self.state.set_removed(group, row, removed)
            self._paint(group)

        self._act(mark)

    def merge_visible(self, merge: bool) -> None:
        def mark() -> None:
            self.state.set_merge_visible(merge)
            self._build_cards()

        self._act(mark)

    def pick_filter(self, group_filter: GroupFilter) -> None:
        self._turn_page(lambda: self.state.set_filter(group_filter))

    def go_to(self, page: int) -> None:
        self._turn_page(lambda: self.state.go_to(page))

    def clear_search(self) -> None:
        def clear() -> None:
            self._turn += 1
            self.search.value = ""
            self.state.search("")
            self.state.set_filter("all")

        self._turn_page(clear)

    async def _search(self, _event: object = None) -> None:
        self._turn += 1
        turn = self._turn
        await asyncio.sleep(SEARCH_DELAY_S)
        if turn == self._turn and self._alive():
            query = self.search.value or ""
            self._turn_page(lambda: self.state.search(query))

    def _turn_page(self, action: Callable[[], None]) -> None:
        """Ação que troca os grupos mostrados e volta ao alto."""

        def turn() -> None:
            action()
            self._build_cards()

        self._act(turn, top=True)

    def _act(self, action: Callable[[], None], *, top: bool = False) -> None:
        """Muda o estado e redesenha; falha leva só o tipo, sem células."""
        failure = ""
        try:
            action()
            self._update_band()
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            failure = type(error).__name__
        if failure:
            self._on_error(failure)
            return
        self._refresh()
        if top:
            self._on_page()

    def _update_band(self) -> None:
        total = len(self._screen.groups)
        merging = self.state.merge_count
        unit = "grupo" if total == 1 else "grupos"
        parts = [self._context, f"{number(total)} {unit}"]
        if total:
            parts += [
                f"{number(merging)} para mesclar",
                "quem não for marcado continua separado",
            ]
        self.summary.value = " · ".join(part for part in parts if part)
        for (group_filter, label), button in zip(
            _FILTERS, self.chips.values(), strict=True
        ):
            active = group_filter == self.state.filter
            button.content = f"{label} ({number(self.state.count(group_filter))})"
            button.icon = ft.Icons.CHECK if active else None
            button.style = ft.ButtonStyle(
                bgcolor=theme.palette.SELECTED_BG if active else None,
                color=theme.palette.TEXT,
            )
        shown = len(self.state.visible)
        narrowed = self.state.filter != "all" or bool(self.state.query.strip())
        self.merge_shown.content = (
            f"Mesclar mostrados ({number(shown)})" if narrowed else "Mesclar todos"
        )
        self.split_shown.content = (
            f"Desmarcar mostrados ({number(shown)})" if narrowed else "Nenhum"
        )
        self.merge_shown.disabled = self.split_shown.disabled = not shown
        self.pager.visible = self.state.page_count > 1
        self.page_text.value = (
            f"Página {self.state.page + 1} de {self.state.page_count}"
        )
        self.previous.disabled = self.state.page == 0
        self.following.disabled = self.state.page >= self.state.page_count - 1

    def _build_cards(self) -> None:
        self.cards, self.buttons = {}, {}
        segments = self.state.page_segments
        if not segments:
            self.body.controls = [self._empty()]
            return
        self.body.controls = [self._card(segment) for segment in segments]

    def _empty(self) -> ft.Control:
        filtered = bool(self._screen.groups)
        title = (
            "Nenhum grupo com essa busca e esse filtro."
            if filtered
            else "Nada para juntar nesta planilha."
        )
        controls: list[ft.Control] = [
            ft.Text(title, size=theme.FONT_SM, weight=ft.FontWeight.BOLD)
        ]
        if filtered:
            controls.append(
                ft.OutlinedButton(
                    "Limpar busca e filtro", on_click=lambda _e: self.clear_search()
                )
            )
        else:
            controls.append(
                ft.Text(
                    "Continue para gerar o resultado sem mesclagens.",
                    size=theme.FONT_SM,
                    color=theme.palette.MUTED,
                )
            )
        return ft.Container(
            content=ft.Column(
                controls=controls,
                spacing=_GAP,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=40,
            alignment=ft.Alignment.TOP_CENTER,
        )

    def _name(self, group: int) -> str:
        """1º valor da 1ª linha, o nome do grupo."""
        first = self._screen.groups[group].rows[0]
        columns = self._screen.columns
        if not columns:
            return "—"
        return display_text(first[columns[0].key], columns[0]) or "—"

    def _card(self, segment: Segment) -> ft.Control:
        group = segment.group
        name = self._name(group)
        title = f"{name} (continuação)" if segment.start else name
        card = _Card(
            segment=segment,
            arrow=ft.IconButton(
                ft.Icons.EXPAND_MORE, on_click=lambda _e: self.toggle(group)
            ),
            count=ft.Text("", size=theme.FONT_SM, color=theme.palette.SUBTLE_TEXT),
            check=ft.Checkbox(
                label="Mesclar",
                semantics_label=f"Mesclar grupo {name}",
                on_change=lambda e: self.set_merge(group, bool(e.control.value)),
            ),
            warning=ft.Text("", size=theme.FONT_SM, color=theme.palette.TEXT),
            body=ft.Column(spacing=0),
        )
        self.cards[group] = card
        header = ft.Row(
            controls=[
                card.arrow,
                ft.Container(
                    ft.Column(
                        controls=[
                            ft.Text(
                                title, size=theme.FONT_SM, weight=ft.FontWeight.BOLD
                            ),
                            card.count,
                        ],
                        spacing=0,
                    ),
                    expand=True,
                ),
                card.check,
            ],
            spacing=_GAP,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._paint(group)
        return ft.Container(
            content=ft.Column(controls=[header, card.warning, card.body], spacing=4),
            border=ft.Border.all(1, theme.palette.BORDER),
            border_radius=10,
            bgcolor=theme.palette.SURFACE,
            padding=_GAP,
        )

    def _paint(self, group: int, *, rows: bool = True) -> None:
        """Atualiza o cartão no lugar; ``rows`` refaz também as linhas."""
        card = self.cards[group]
        name = self._name(group)
        opened = group not in self._closed
        kept = len(self.state.kept(group))
        card.arrow.icon = ft.Icons.EXPAND_MORE if opened else ft.Icons.CHEVRON_RIGHT
        card.arrow.tooltip = f"{'Fechar' if opened else 'Abrir'} grupo {name}"
        card.count.value = f"{number(kept)} {'linha' if kept == 1 else 'linhas'}"
        card.check.value = self.state.merges(group)
        card.check.disabled = not self.state.can_merge(group)
        # A caixa travada é quase igual à desmarcada: o rótulo também apaga.
        card.check.label_style = (
            ft.TextStyle(color=theme.palette.MUTED) if card.check.disabled else None
        )
        left = "Sobrou 1 linha" if kept else "Nenhuma linha sobrou"
        card.warning.value = f"⚠ {left}: nada a mesclar"
        card.warning.visible = not self.state.can_merge(group)
        card.body.visible = opened
        if rows:
            card.body.controls = self._rows(card.segment) if opened else []

    def _rows(self, segment: Segment) -> list[ft.Control]:
        rows = range(segment.start, segment.end)
        if self._layout == "blocks":
            return [self._block(segment.group, row) for row in rows]
        table = ft.Column(
            controls=[
                self._header(),
                *(self._line(segment.group, row) for row in rows),
            ],
            spacing=0,
        )
        if self._layout == "scroll":
            table.width = self._minimum_width()
            return [ft.Row(controls=[table], scroll=ft.ScrollMode.ALWAYS)]
        return [table]

    def _header(self) -> ft.Control:
        cells: list[ft.Control] = [
            ft.Container(
                ft.Text(
                    column.label,
                    size=theme.FONT_XS,
                    weight=ft.FontWeight.BOLD,
                    color=theme.palette.SUBTLE_TEXT,
                ),
                expand=minimum(column),
            )
            for column in self._screen.columns
        ]
        cells.append(ft.Container(width=_ACTION_WIDTH))
        return row_box(ft.Row(controls=cells, spacing=_GAP), selected=False)

    def _line(self, group: int, row: int) -> ft.Control:
        cells: list[ft.Control] = [
            ft.Container(self._cell(group, row, column), expand=minimum(column))
            for column in self._screen.columns
        ]
        cells.append(ft.Container(self._button(group, row), width=_ACTION_WIDTH))
        return row_box(ft.Row(controls=cells, spacing=_GAP), selected=False)

    def _block(self, group: int, row: int) -> ft.Control:
        lines: list[ft.Control] = [
            ft.Row(
                controls=[
                    ft.Container(
                        ft.Text(
                            column.label,
                            size=theme.FONT_XS,
                            color=theme.palette.SUBTLE_TEXT,
                        ),
                        width=_LABEL_WIDTH,
                    ),
                    ft.Container(self._cell(group, row, column), expand=True),
                ],
                spacing=_GAP,
            )
            for column in self._screen.columns
        ]
        lines.append(
            ft.Row(
                controls=[self._button(group, row)],
                alignment=ft.MainAxisAlignment.END,
            )
        )
        return row_box(ft.Column(controls=lines, spacing=4), selected=False)

    def _cell(self, group: int, row: int, column: Column) -> ft.Control:
        value = self._screen.groups[group].rows[row][column.key]
        cell = read_only(value, column, wrap=True)
        if self.state.is_removed(group, row) and isinstance(cell, ft.Text):
            cell.color = theme.palette.SUBTLE_TEXT
            cell.style = ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH)
        return cell

    def _button(self, group: int, row: int) -> ft.Control:
        removed = self.state.is_removed(group, row)
        text = "É o mesmo" if removed else "Não é o mesmo"
        button = ft.TextButton(
            text,
            on_click=lambda _e: self.set_removed(
                group, row, not self.state.is_removed(group, row)
            ),
        )
        self.buttons[group, row] = button
        label = f"{text}: linha {row + 1} do grupo {self._name(group)}"
        return ft.Semantics(label=label, content=button)

    def _minimum_width(self) -> int:
        widths = [minimum(column) for column in self._screen.columns]
        widths.append(_ACTION_WIDTH)
        return sum(widths) + _GAP * (len(widths) - 1)

    def _layout_for(self, width: float) -> str:
        if width < BLOCK_WIDTH:
            return "blocks"
        narrow = width - _CARD_EXTRA < self._minimum_width()
        return "scroll" if narrow else "table"


__all__ = ["BLOCK_WIDTH", "PluginGroups"]
