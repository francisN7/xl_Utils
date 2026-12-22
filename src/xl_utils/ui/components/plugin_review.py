"""Revisão pedida por um plugin: busca, filtros, lote, linhas e páginas.

Desenha um ``ReviewState`` (ADR 0043, adendo S45c). Só as linhas da página viram
controles. Faixa e paginação são criadas uma vez e apenas atualizadas, para a
busca não perder o foco nem os botões perderem cliques.
"""

import asyncio
from collections.abc import Callable

import flet as ft

from xl_utils.core.plugins.review import ALL_ROWS, ReviewState, RowFilter
from xl_utils.core.plugins.screens import Column, ReviewAnswer, ReviewScreen
from xl_utils.core.text import cell_text
from xl_utils.ui import theme

MAX_WIDTH = 1200
# Área de tabela abaixo da qual cada linha vira um bloco.
BLOCK_WIDTH = 600
SEARCH_DELAY_S = 0.3
_SELECT_WIDTH = 40
_NUMBER_WIDTH = 56
_GAP = 8
# Largura mínima por tipo de coluna; sobrando espaço, cresce nesta proporção.
_EDIT_WIDTH = 160
_READ_WIDTH = 120
_CHOICE_WIDTH = 160
_BOOL_WIDTH = 80
_LONG_TEXT = 30


class PluginReview:
    """Controles da revisão; ``refresh`` reenvia a tela depois de cada ação."""

    def __init__(
        self,
        screen: ReviewScreen,
        *,
        width: float,
        refresh: Callable[[], None],
        alive: Callable[[], bool],
        on_error: Callable[[str], None],
        on_page: Callable[[], None],
    ) -> None:
        self.state = ReviewState(screen)
        self._screen = screen
        self._width = width
        self._refresh = refresh
        self._alive = alive
        self._on_error = on_error
        self._on_page = on_page
        self._turn = 0
        self.checks: dict[int, ft.Checkbox] = {}
        self.cells: dict[tuple[int, str], ft.Control] = {}
        self.search = ft.TextField(
            hint_text="Buscar na tabela",
            dense=True,
            text_size=theme.FONT_SM,
            width=260,
            on_change=self._search,
        )
        self.chips = {
            row_filter: ft.OutlinedButton(
                label, on_click=lambda _e, f=row_filter: self.pick_filter(f)
            )
            for row_filter, label in self._filters()
        }
        self._labels = dict(self._filters())
        self.total = ft.Text("", size=theme.FONT_SM, color=theme.palette.MUTED)
        self.band = ft.Column(
            controls=[
                ft.Row(
                    controls=[self.search, *self.chips.values(), self.total],
                    spacing=_GAP,
                    run_spacing=_GAP,
                    wrap=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                self._batch_bar(),
            ],
            spacing=_GAP,
            visible=bool(screen.rows),
        )
        self.body = ft.Column(spacing=0)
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
        self._build_rows()
        self._update_band()

    @property
    def edited(self) -> bool:
        return self.state.has_edits

    @property
    def pending_count(self) -> int:
        row_filter = self.state.pending_filter
        return 0 if row_filter is None else self.state.count(row_filter)

    def answer(self) -> ReviewAnswer:
        return self.state.answer()

    def resize(self, width: float) -> bool:
        """Refaz as linhas só se a largura muda o desenho; diz se refez."""
        layout = self._layout_for(width)
        self._width = width
        if layout == self._layout:
            return False
        self._layout = layout
        self._build_rows()
        return True

    def pick_filter(self, row_filter: RowFilter) -> None:
        self._act(lambda: self.state.set_filter(row_filter), top=True)

    def go_to(self, page: int) -> None:
        self._act(lambda: self.state.go_to(page), top=True)

    def _pick_batch(self, value: str | None) -> None:
        self.batch_choice.value = value

    def apply_batch(self) -> None:
        choice = self.batch_choice.value
        if choice:
            self._act(lambda: self.state.apply_to_selected(choice))

    def select(self, row: int, selected: bool) -> None:
        def mark() -> None:
            self.state.select(row, selected)
            self._paint_selection(row)

        self._act(mark, rows=False)

    def select_page(self, selected: bool) -> None:
        def mark() -> None:
            for row in self.state.page_rows:
                self.state.select(row, selected)

        self._act(mark)

    def select_filtered(self) -> None:
        self._act(self.state.select_visible)

    def clear_selection(self) -> None:
        self._act(self.state.clear_selection)

    def clear_search(self) -> None:
        def clear() -> None:
            self._turn += 1
            self.search.value = ""
            self.state.search("")
            self.state.set_filter(ALL_ROWS)

        self._act(clear, top=True)

    def edit(self, row: int, key: str, value: object) -> None:
        """Grava sem redesenhar: trocar controles agora tiraria o foco."""
        self.state.set_value(row, key, value)

    async def _search(self, _event: object = None) -> None:
        self._turn += 1
        turn = self._turn
        await asyncio.sleep(SEARCH_DELAY_S)
        if turn == self._turn and self._alive():
            query = self.search.value or ""
            self._act(lambda: self.state.search(query), top=True)

    def _act(
        self, action: Callable[[], None], *, rows: bool = True, top: bool = False
    ) -> None:
        """Muda o estado e redesenha; falha leva só o tipo, sem células."""
        failure = ""
        try:
            action()
            if rows:
                self._build_rows()
            self._update_band()
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            failure = type(error).__name__
        if failure:
            self._on_error(failure)
            return
        self._refresh()
        if top:
            self._on_page()

    def _update_counts(self, _event: object = None) -> None:
        self._act(lambda: None, rows=False)

    def _filters(self) -> list[tuple[RowFilter, str]]:
        found: list[tuple[RowFilter, str]] = []
        column = self.state.action_column
        if column is not None:
            pending = self._screen.pending
            choices = dict.fromkeys(column.choices)
            first = [pending[1]] if pending else []
            found += [
                (RowFilter("choice", choice), choice)
                for choice in dict.fromkeys([*first, *choices])
            ]
        if any(c.kind == "text" and c.editable for c in self._screen.columns):
            found.append((RowFilter("empty"), "Em branco"))
        found += [(RowFilter("edited"), "Editadas"), (ALL_ROWS, "Todas")]
        return found

    def _batch_bar(self) -> ft.Control:
        column = self.state.action_column
        choices = () if column is None else tuple(dict.fromkeys(column.choices))
        self.batch_count = ft.Text("", size=theme.FONT_SM, weight=ft.FontWeight.BOLD)
        self.batch_choice = ft.Dropdown(
            value=choices[0] if choices else None,
            options=[ft.DropdownOption(key=c, text=c) for c in choices],
            dense=True,
            text_size=theme.FONT_SM,
            width=200,
            # Sem evento, o cliente pode demorar a mandar a escolha e “Aplicar”
            # gravaria a anterior.
            on_select=lambda e: self._pick_batch(e.control.value),
        )
        self.filtered_button = ft.TextButton(
            "", on_click=lambda _e: self.select_filtered()
        )
        self.batch_bar = ft.Container(
            content=ft.Row(
                controls=[
                    self.batch_count,
                    ft.Text(
                        "" if column is None else f"{column.label}:",
                        size=theme.FONT_SM,
                    ),
                    self.batch_choice,
                    ft.FilledButton("Aplicar", on_click=lambda _e: self.apply_batch()),
                    self.filtered_button,
                    ft.TextButton(
                        "Limpar seleção", on_click=lambda _e: self.clear_selection()
                    ),
                ],
                spacing=_GAP,
                run_spacing=_GAP,
                wrap=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=theme.palette.SELECTED_BG,
            border=ft.Border.all(1, theme.palette.PURPLE),
            border_radius=8,
            padding=_GAP,
            visible=False,
        )
        return self.batch_bar

    def _update_band(self) -> None:
        for row_filter, button in self.chips.items():
            active = row_filter == self.state.filter
            label = self._labels[row_filter]
            button.content = f"{label} ({_number(self.state.count(row_filter))})"
            button.icon = ft.Icons.CHECK if active else None
            button.style = ft.ButtonStyle(
                bgcolor=theme.palette.SELECTED_BG if active else None,
                color=theme.palette.TEXT,
            )
        visible, selected = len(self.state.visible), len(self.state.selected)
        self.total.value = f"{_number(visible)} no filtro"
        self.batch_bar.visible = bool(selected)
        self.batch_count.value = f"{_number(selected)} selecionada(s) ·"
        self.filtered_button.content = f"Selecionar as {_number(visible)} do filtro"
        self.filtered_button.visible = selected < visible
        self.pager.visible = bool(visible)
        self.page_text.value = (
            f"Página {self.state.page + 1} de {self.state.page_count}"
        )
        self.previous.disabled = self.state.page == 0
        self.following.disabled = self.state.page >= self.state.page_count - 1

    def _minimum_width(self) -> int:
        widths = [_minimum(column) for column in self._screen.columns]
        widths.append(_NUMBER_WIDTH)
        if self.state.action_column is not None:
            widths.append(_SELECT_WIDTH)
        return sum(widths) + _GAP * (len(widths) - 1)

    def _layout_for(self, width: float) -> str:
        if width < BLOCK_WIDTH:
            return "blocks"
        return "scroll" if width < self._minimum_width() else "table"

    def _build_rows(self) -> None:
        self.checks, self.cells = {}, {}
        self.lines: dict[int, ft.Container] = {}
        self.page_check: ft.Checkbox | None = None
        rows = self.state.page_rows
        if not rows:
            self.body.controls = [self._empty()]
        elif self._layout == "blocks":
            head = [self._page_check(labeled=True)]
            self.body.controls = [*head, *(self._block(row) for row in rows)]
        else:
            table = ft.Column(
                controls=[self._header(), *(self._line(row) for row in rows)],
                spacing=0,
            )
            if self._layout == "scroll":
                table.width = self._minimum_width()
                self.body.controls = [
                    ft.Row(controls=[table], scroll=ft.ScrollMode.ALWAYS)
                ]
            else:
                self.body.controls = [table]

    def _empty(self) -> ft.Control:
        text = "O plugin não trouxe nenhuma linha para revisar."
        controls: list[ft.Control] = [
            ft.Icon(ft.Icons.TABLE_ROWS, size=40, color=theme.palette.MUTED)
        ]
        if self._screen.rows:
            text = "Nenhuma linha com essa busca e esse filtro."
        controls.append(ft.Text(text, size=theme.FONT_SM))
        if self._screen.rows:
            controls.append(
                ft.OutlinedButton(
                    "Limpar busca e filtro", on_click=lambda _e: self.clear_search()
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

    def _page_check(self, *, labeled: bool = False) -> ft.Control:
        if self.state.action_column is None:
            return ft.Container()
        self.page_check = ft.Checkbox(
            value=self._page_selected(),
            label="Selecionar esta página" if labeled else None,
            semantics_label="Selecionar esta página",
            on_change=lambda e: self.select_page(bool(e.control.value)),
        )
        return self.page_check

    def _page_selected(self) -> bool:
        rows = self.state.page_rows
        return bool(rows) and set(rows) <= self.state.selected

    def _paint_selection(self, row: int) -> None:
        """Marca a linha sem refazer a tabela."""
        if line := self.lines.get(row):
            line.bgcolor = _row_color(row in self.state.selected)
        if self.page_check is not None:
            self.page_check.value = self._page_selected()

    def _header(self) -> ft.Control:
        def title(text: str) -> ft.Control:
            return ft.Text(
                text,
                size=theme.FONT_XS,
                weight=ft.FontWeight.BOLD,
                color=theme.palette.MUTED,
                max_lines=1,
                overflow=ft.TextOverflow.ELLIPSIS,
                tooltip=text if len(text) > _LONG_TEXT // 2 else None,
            )

        cells: list[ft.Control] = []
        if self.state.action_column is not None:
            cells.append(ft.Container(self._page_check(), width=_SELECT_WIDTH))
        cells.append(ft.Container(title("Linha"), width=_NUMBER_WIDTH))
        cells += [
            ft.Container(
                title(f"{c.label} ✎" if c.editable else c.label), expand=_minimum(c)
            )
            for c in self._screen.columns
        ]
        return _row_box(ft.Row(controls=cells, spacing=_GAP), selected=False)

    def _line(self, row: int) -> ft.Control:
        cells: list[ft.Control] = []
        if self.state.action_column is not None:
            cells.append(ft.Container(self._check(row), width=_SELECT_WIDTH))
        number = ft.Text(str(row + 1), size=theme.FONT_XS, color=theme.palette.MUTED)
        cells.append(ft.Container(number, width=_NUMBER_WIDTH))
        cells += [
            ft.Container(self._cell(row, column), expand=_minimum(column))
            for column in self._screen.columns
        ]
        line = ft.Row(controls=cells, spacing=_GAP)
        return self._selectable_box(row, line)

    def _block(self, row: int) -> ft.Control:
        def pair(name: str, control: ft.Control) -> ft.Control:
            label = ft.Text(name, size=theme.FONT_XS, color=theme.palette.MUTED)
            return ft.Row(
                controls=[
                    ft.Container(label, width=110),
                    ft.Container(control, expand=True),
                ],
                spacing=_GAP,
            )

        lines: list[ft.Control] = []
        if self.state.action_column is not None:
            lines.append(pair("Selecionar", self._check(row)))
        lines.append(pair("Linha", ft.Text(str(row + 1), size=theme.FONT_XS)))
        lines += [
            pair(c.label, self._cell(row, c, wrap=True)) for c in self._screen.columns
        ]
        return self._selectable_box(row, ft.Column(controls=lines, spacing=4))

    def _selectable_box(self, row: int, content: ft.Control) -> ft.Container:
        box = _row_box(content, selected=row in self.state.selected)
        self.lines[row] = box
        return box

    def _check(self, row: int) -> ft.Checkbox:
        check = ft.Checkbox(
            value=row in self.state.selected,
            semantics_label=f"Selecionar linha {row + 1}",
            on_change=lambda e: self.select(row, bool(e.control.value)),
        )
        self.checks[row] = check
        return check

    def _cell(self, row: int, column: Column, *, wrap: bool = False) -> ft.Control:
        value = self.state.value(row, column.key)
        if not column.editable:
            return _read_only(value, column, wrap=wrap)
        name = f"{column.label}, linha {row + 1}"
        if column.kind == "bool":
            control: ft.Control = ft.Checkbox(
                value=bool(value),
                semantics_label=name,
                on_change=lambda e: self._choose(row, column, bool(e.control.value)),
            )
            self.cells[row, column.key] = control
            return control
        if column.kind == "choice":
            control = ft.Dropdown(
                value=str(value),
                options=[
                    ft.DropdownOption(key=c, text=c)
                    for c in dict.fromkeys(column.choices)
                ],
                dense=True,
                text_size=theme.FONT_SM,
                expand=True,
                on_select=lambda e: self._choose(row, column, e.control.value),
            )
        else:
            text = str(value)
            # Campo de uma linha apaga as quebras na primeira tecla.
            multiline = "\n" in str(self._screen.rows[row][column.key]) or "\n" in text
            control = ft.TextField(
                value=text,
                multiline=multiline,
                min_lines=1,
                max_lines=4 if multiline else 1,
                hint_text="(vazio)",
                dense=True,
                text_size=theme.FONT_SM,
                on_change=lambda e: self.edit(row, column.key, e.control.value or ""),
                on_blur=self._update_counts,
            )
        self.cells[row, column.key] = control
        return ft.Semantics(label=name, content=control)

    def _choose(self, row: int, column: Column, value: object) -> None:
        """Lista e caixa não têm texto em digitação: já atualiza as contagens."""
        self._act(lambda: self.state.set_value(row, column.key, value), rows=False)


def _read_only(value: object, column: Column, *, wrap: bool) -> ft.Control:
    text = cell_text(value)
    if column.kind == "bool" and text:
        text = "Sim" if value else "Não"
    return ft.Text(
        text or "—",
        size=theme.FONT_SM,
        max_lines=None if wrap else 1,
        overflow=ft.TextOverflow.CLIP if wrap else ft.TextOverflow.ELLIPSIS,
        tooltip=text if not wrap and len(text) > _LONG_TEXT // 2 else None,
    )


def _row_box(content: ft.Control, *, selected: bool) -> ft.Container:
    return ft.Container(
        content=content,
        padding=ft.Padding.symmetric(vertical=4, horizontal=4),
        border=ft.Border.only(bottom=ft.BorderSide(1, theme.palette.BORDER)),
        bgcolor=_row_color(selected),
    )


def _row_color(selected: bool) -> str | None:
    return theme.palette.SELECTED_BG if selected else None


def _minimum(column: Column) -> int:
    if column.kind == "bool":
        return _BOOL_WIDTH
    if column.kind == "choice":
        return _CHOICE_WIDTH
    return _EDIT_WIDTH if column.editable else _READ_WIDTH


def _number(value: int) -> str:
    return f"{value:,}".replace(",", ".")


__all__ = ["BLOCK_WIDTH", "MAX_WIDTH", "PluginReview"]
