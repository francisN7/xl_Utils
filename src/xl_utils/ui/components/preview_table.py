"""Prévia de planilha somente leitura, limitada às primeiras linhas."""

import contextlib
from collections.abc import Callable

import flet as ft
import pandas as pd

from xl_utils.ui import theme
from xl_utils.ui.components.overlay_host import OverlayHost

# Linhas mostradas na prévia (normal e expandida); o arquivo gravado tem todas.
MAX_ROWS = 15
# Largura máxima de uma célula (e do cabeçalho) da prévia, em px.
CELL_MAX_WIDTH = 260
# Quantos caracteres cabem, por estimativa, em CELL_MAX_WIDTH com FONT_XS;
# acima disso a célula ganha largura fixa e tooltip com o texto inteiro.
CELL_MAX_CHARS = 40

Dispatcher = Callable[[Callable[[], None]], object]


class PreviewTable:
    """Mostra as primeiras linhas de uma aba de resultado."""

    def __init__(self) -> None:
        self._frames: dict[str, pd.DataFrame] = {}
        self._dispatch: Dispatcher | None = None
        self._overlay: OverlayHost | None = None
        self._expanded = False
        self._sheet = _sheet_dropdown(self._sheet_changed)
        self._full_sheet = _sheet_dropdown(self._sheet_changed)
        self._empty = ft.Text(
            "Nenhum resultado para pré-visualizar.",
            size=theme.FONT_SM,
            color=theme.palette.MUTED,
        )
        self._body = ft.Container(
            height=0,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )
        self._expand_button = ft.IconButton(
            icon=ft.Icons.FULLSCREEN,
            icon_size=18,
            tooltip="Expandir a prévia",
            visible=False,
            on_click=lambda _event: self.expand(),
        )
        self.control = ft.Column(
            controls=[
                ft.Row(
                    controls=[_title(), self._sheet, self._expand_button],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                self._empty,
                self._body,
            ],
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        self._full_body = ft.Container(
            expand=True,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )
        self._restore_button = ft.IconButton(
            icon=ft.Icons.FULLSCREEN_EXIT,
            icon_size=18,
            tooltip="Restaurar a prévia",
            on_click=lambda _event: self.restore(),
        )
        self._full_panel = ft.Container(
            content=ft.Column(
                controls=[
                    # A reserva deixa o Restaurar fora do menu do topo, que
                    # fica por cima de tudo no canto direito.
                    theme.menu_band(
                        ft.Container(
                            content=ft.Row(
                                controls=[
                                    ft.Row(
                                        controls=[_title(), self._full_sheet],
                                        spacing=12,
                                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    ),
                                    self._restore_button,
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            padding=ft.Padding.only(right=theme.TOP_MENU_RESERVE),
                        )
                    ),
                    self._full_body,
                ],
                spacing=10,
                expand=True,
            ),
            padding=24,
            bgcolor=theme.palette.BACKGROUND,
            expand=True,
        )

    @property
    def expanded(self) -> bool:
        """Diz se a prévia está aberta em tela cheia."""
        return self._expanded

    def set_overlay(self, overlay: OverlayHost) -> None:
        """Liga a tela cheia: o painel fica montado para acompanhar o tema."""
        self._overlay = overlay
        overlay.mount(self._full_panel)
        self._expand_button.visible = bool(self._frames)

    def set_dispatcher(self, dispatch: Dispatcher | None) -> None:
        """Agenda as atualizações no loop da página."""
        self._dispatch = dispatch

    def set_frames(self, frames: dict[str, pd.DataFrame] | None) -> None:
        self._frames = dict(frames or {})
        names = list(self._frames)

        if not names:
            if self._expanded:
                self.restore()
            for sheet in (self._sheet, self._full_sheet):
                sheet.visible = False
            self._empty.visible = True
            self._body.content = None
            self._full_body.content = None
            self._body.height = 0
        else:
            self._body.height = 240
            for sheet in (self._sheet, self._full_sheet):
                sheet.options = [
                    ft.DropdownOption(key=name, text=name) for name in names
                ]
                sheet.value = names[0]
                sheet.visible = len(names) > 1
            self._empty.visible = False
            self._show(names[0])
        self._expand_button.visible = bool(names) and self._overlay is not None

        self._refresh()

    def set_frame(self, frame: pd.DataFrame | None, name: str = "Planilha1") -> None:
        self.set_frames({name: frame} if frame is not None else None)

    def expand(self) -> None:
        """Abre a mesma tabela sobre a página, sem reconstruí-la."""
        if self._overlay is None or not self._frames or self._expanded:
            return
        self._expanded = True
        self._full_body.content, self._body.content = self._body.content, None
        self._overlay.show()
        self._refresh()

    def restore(self) -> None:
        """Devolve a tabela ao cartão de resultado, na aba escolhida."""
        if not self._expanded:
            return
        self._expanded = False
        self._body.content, self._full_body.content = self._full_body.content, None
        if self._overlay is not None:
            self._overlay.hide()
        self._refresh()

    def _sheet_changed(self, event=None) -> None:
        control = getattr(event, "control", None)
        value = control.value if control is not None else self._sheet.value
        if value and value in self._frames:
            self._sheet.value = value
            self._full_sheet.value = value
            self._show(value)
            self._refresh()

    def _show(self, name: str) -> None:
        # A rolagem vertical fica por dentro: a roda sobre a tabela deve rolar as
        # linhas, enquanto a linha externa cuida do transbordo horizontal.
        content = ft.Row(
            controls=[
                ft.Column(
                    controls=[self._build_table(self._frames[name])],
                    scroll=ft.ScrollMode.HIDDEN,
                )
            ],
            scroll=ft.ScrollMode.AUTO,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            expand=True,
        )
        if self._expanded:
            self._full_body.content = content
        else:
            self._body.content = content

    def _build_table(self, frame: pd.DataFrame) -> ft.DataTable:
        columns = [
            ft.DataColumn(label=_limited_text(str(column), bold=True))
            for column in frame.columns
        ]
        rows = [
            ft.DataRow(
                cells=[ft.DataCell(_limited_text(_cell(value))) for value in row]
            )
            for row in frame.head(MAX_ROWS).itertuples(index=False, name=None)
        ]

        return ft.DataTable(
            columns=columns,
            rows=rows,
            heading_row_color=theme.palette.BACKGROUND_DEEP,
            heading_text_style=ft.TextStyle(
                color=theme.palette.MUTED,
                size=theme.FONT_XS,
                weight=ft.FontWeight.BOLD,
            ),
            data_text_style=ft.TextStyle(color=theme.palette.TEXT, size=theme.FONT_XS),
            border=ft.Border.all(1, theme.palette.BORDER),
            border_radius=8,
            column_spacing=18,
            horizontal_margin=10,
            data_row_min_height=32,
            data_row_max_height=36,
        )

    def _refresh(self) -> None:
        if self._dispatch is not None:
            self._dispatch(self._update_now)
            return
        self._update_now()

    def _update_now(self) -> None:
        with contextlib.suppress(RuntimeError):
            self.control.update()
        with contextlib.suppress(RuntimeError):
            self._full_panel.update()


def _title() -> ft.Text:
    return ft.Text("Prévia", size=theme.FONT_SM, weight=ft.FontWeight.BOLD)


def _sheet_dropdown(on_select: Callable) -> ft.Dropdown:
    return ft.Dropdown(
        visible=False,
        dense=True,
        width=180,
        text_size=theme.FONT_XS,
        on_select=on_select,
    )


def _cell(value: object) -> str:
    try:
        if pd.isna(value):  # pyright: ignore[reportGeneralTypeIssues]  # array: ValueError abaixo
            return ""
    except TypeError, ValueError:
        pass
    return str(value)


def _is_cut(text: str) -> bool:
    """Diz se a prévia mostra o texto pela metade (longo ou com quebra de linha)."""
    return len(text) > CELL_MAX_CHARS or "\n" in text


def _limited_text(text: str, *, bold: bool = False) -> ft.Control:
    # O Flutter só põe "…" com max_lines; a largura fixa vai só no texto longo,
    # para coluna curta continuar estreita. O tooltip fica no próprio texto:
    # o de DataCell/DataColumn não aparece no hover.
    label = ft.Text(
        text,
        tooltip=text if _is_cut(text) else None,
        size=theme.FONT_XS,
        weight=ft.FontWeight.BOLD if bold else None,
        max_lines=1,
        no_wrap=True,
        overflow=ft.TextOverflow.ELLIPSIS,
    )
    if len(text) > CELL_MAX_CHARS:
        return ft.Container(content=label, width=CELL_MAX_WIDTH)
    return label
