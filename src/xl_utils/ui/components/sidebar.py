"""Barra lateral Dracula própria, montada para alinhar ícones e rótulos."""

import contextlib
from collections.abc import Callable, Sequence
from typing import cast

import flet as ft

from xl_utils.shared import about
from xl_utils.ui import theme
from xl_utils.ui.assets import asset_path
from xl_utils.ui.pages.registry import ToolPage

LOGO_SIZE = 36
HOME_ID = "home"
WIDE_WIDTH = 260
COMPACT_WIDTH = 72
# Abaixo desta largura de página a sidebar vira trilho de ícones (S38).
COMPACT_BREAKPOINT = 900


def is_compact_width(width: float | None) -> bool:
    """Diz se a página é estreita o bastante para o trilho de ícones."""
    return width is not None and width < COMPACT_BREAKPOINT


def logo_mark() -> ft.Control:
    """Ícone do app em `assets/icon.png`; sem o arquivo, o quadrado com “x”."""
    icon = asset_path("icon.png")
    if icon is not None:
        return ft.Image(
            src=icon.read_bytes(),
            width=LOGO_SIZE,
            height=LOGO_SIZE,
            fit=ft.BoxFit.CONTAIN,
            border_radius=9,
        )
    return ft.Container(
        content=ft.Text(
            "x",
            size=19,
            weight=ft.FontWeight.BOLD,
            color=theme.palette.BACKGROUND_DEEP,
        ),
        width=LOGO_SIZE,
        height=LOGO_SIZE,
        bgcolor=theme.palette.PURPLE,
        border_radius=9,
        alignment=ft.Alignment.CENTER,
    )


class Sidebar:
    """Barra lateral: Início, ferramentas e páginas de rodapé.

    Larga (260 px) por padrão; em página estreita vira trilho de ícones
    (`COMPACT_WIDTH`), com o nome de cada item no tooltip. Os itens são
    identificados pelo `id` da página (`HOME_ID` para o Início), nunca pela
    posição, para que a ordem da lista não afete a navegação.
    """

    def __init__(
        self,
        tools: Sequence[ToolPage],
        on_select: Callable[[str], None],
        *,
        footer: Sequence[ToolPage] = (),
        selected: str = HOME_ID,
        theme_mode: str = "dark",
        on_theme_change: Callable[[str], None] | None = None,
        on_about: Callable[[], None] | None = None,
        compact: bool = False,
    ) -> None:
        self._on_select = on_select
        self._on_about = on_about
        self._theme_mode = theme_mode
        self._on_theme_change = on_theme_change
        self._footer_pages = tuple(footer)
        self._items: dict[str, tuple[ft.Container, ft.Icon, ft.Text]] = {}
        self._compact = False

        navigation = ft.Column(
            controls=[
                self._item(HOME_ID, ft.Icons.HOME, "Início"),
                *[self._item(tool.id, tool.icon, tool.label) for tool in tools],
            ],
            spacing=2,
        )

        self.control = ft.Container(
            content=ft.Column(
                controls=[
                    self._logo(),
                    navigation,
                    ft.Container(expand=True),
                    self._footer(),
                ],
                spacing=0,
                expand=True,
            ),
            width=WIDE_WIDTH,
            bgcolor=theme.palette.BACKGROUND_DEEP,
            border=ft.Border.only(
                right=ft.BorderSide(1, theme.palette.BORDER),
            ),
            padding=ft.Padding.only(
                left=10,
                right=10,
                top=12,
                bottom=12,
            ),
        )
        if compact:
            self._apply_compact(True)
        self.select(selected)

    @property
    def compact(self) -> bool:
        """Se a sidebar está no modo trilho de ícones."""
        return self._compact

    def set_compact(self, compact: bool) -> bool:
        """Alterna larga × trilho; só redesenha se o modo mudou (resize é frequente)."""
        if compact == self._compact:
            return False
        self._apply_compact(compact)
        self._refresh()
        return True

    def _apply_compact(self, compact: bool) -> None:
        self._compact = compact
        self.control.width = COMPACT_WIDTH if compact else WIDE_WIDTH
        alignment = (
            ft.MainAxisAlignment.CENTER if compact else ft.MainAxisAlignment.START
        )
        for container, _icon, label in self._items.values():
            label.visible = not compact
            container.tooltip = label.value if compact else None
            container.content.alignment = alignment  # pyright: ignore[reportAttributeAccessIssue, reportOptionalMemberAccess]  # content é Row
        self._logo_title.visible = not compact
        self._logo_row.alignment = alignment
        self._logo_box.padding = ft.Padding.only(
            left=0 if compact else 8, top=6, bottom=20
        )
        self._theme_button.visible = not compact
        self._theme_icon_button.visible = compact
        self._version_text.visible = not compact
        self._status.padding = ft.Padding.only(left=0 if compact else 2, top=6)
        # o conteúdo do status é uma Column montada no __init__
        status_column = cast(ft.Column, self._status.content)
        status_column.horizontal_alignment = (
            ft.CrossAxisAlignment.CENTER if compact else ft.CrossAxisAlignment.START
        )

    def select(self, page_id: str) -> None:
        """Destaca um item (lista ou rodapé) e devolve os demais ao neutro."""
        for item_id, (container, icon, label) in self._items.items():
            active = item_id == page_id
            container.bgcolor = theme.palette.SURFACE if active else None
            icon.color = theme.palette.PURPLE if active else theme.palette.MUTED
            label.color = theme.palette.TEXT if active else theme.palette.SUBTLE_TEXT
        self._refresh()

    def _item(
        self,
        page_id: str,
        icon: ft.IconData,
        label: str,
    ) -> ft.Container:
        icon_control = ft.Icon(icon, size=20, color=theme.palette.MUTED)
        label_control = ft.Text(
            label,
            size=14,
            color=theme.palette.SUBTLE_TEXT,
            expand=True,
        )
        container = ft.Container(
            content=ft.Row(
                controls=[icon_control, label_control],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(vertical=10, horizontal=10),
            border_radius=8,
            on_click=lambda _event, item_id=page_id: self._click(item_id),
            ink=True,
        )
        self._items[page_id] = (container, icon_control, label_control)
        return container

    def _click(self, page_id: str) -> None:
        self.select(page_id)
        self._on_select(page_id)

    def _logo(self) -> ft.Control:
        self._logo_title = title = ft.Column(
            controls=[
                ft.Text(
                    "xl_Utils",
                    size=17,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text(
                    "planilhas",
                    size=theme.FONT_XS,
                    color=theme.palette.MUTED,
                ),
            ],
            spacing=0,
            expand=True,
        )
        self._logo_row = ft.Row(
            controls=[logo_mark(), title],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._logo_box = ft.Container(
            content=self._logo_row,
            padding=ft.Padding.only(left=8, top=6, bottom=20),
        )
        return self._logo_box

    def _footer(self) -> ft.Control:
        self._theme_button = ft.TextButton(
            self._theme_action_label(),
            icon=self._theme_action_icon(),
            on_click=self._toggle_theme,
            style=ft.ButtonStyle(
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                text_style=ft.TextStyle(size=theme.FONT_SM),
                color=theme.palette.SUBTLE_TEXT,
                icon_color=theme.palette.MUTED,
            ),
        )
        # No trilho o rótulo não cabe: o mesmo comando vira só ícone com tooltip.
        self._theme_icon_button = ft.IconButton(
            icon=self._theme_action_icon(),
            icon_color=theme.palette.MUTED,
            icon_size=20,
            tooltip=self._theme_action_label(),
            on_click=self._toggle_theme,
            visible=False,
        )
        footer_items = [
            self._item(page.id, page.icon, page.label) for page in self._footer_pages
        ]
        self._version_text = ft.Text(
            about.version_label(),
            size=theme.FONT_XS,
            color=theme.palette.MUTED,
        )
        self._version_button = ft.TextButton(
            content=ft.Row(
                controls=[
                    ft.Container(
                        width=7,
                        height=7,
                        border_radius=999,
                        bgcolor=theme.palette.GREEN,
                    ),
                    self._version_text,
                ],
                spacing=7,
                tight=True,
            ),
            tooltip="Sobre o xl_Utils",
            on_click=self._open_about,
            style=ft.ButtonStyle(
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                overlay_color=theme.palette.SELECTED_BG,
            ),
        )
        self._status = ft.Container(
            content=ft.Column(
                controls=[
                    self._theme_button,
                    self._theme_icon_button,
                    self._version_button,
                ],
                spacing=2,
            ),
            padding=ft.Padding.only(left=2, top=6),
        )
        return ft.Column(controls=[*footer_items, self._status], spacing=2)

    def _open_about(self, _event: object = None) -> None:
        if self._on_about is not None:
            self._on_about()

    def _theme_action_label(self) -> str:
        return "Tema claro" if self._theme_mode == "dark" else "Tema escuro"

    def _theme_action_icon(self) -> ft.IconData:
        return ft.Icons.LIGHT_MODE if self._theme_mode == "dark" else ft.Icons.DARK_MODE

    def _toggle_theme(self, _event: object = None) -> None:
        self._theme_mode = "light" if self._theme_mode == "dark" else "dark"
        self._theme_button.content = self._theme_action_label()
        self._theme_button.icon = self._theme_action_icon()
        self._theme_icon_button.icon = self._theme_action_icon()
        self._theme_icon_button.tooltip = self._theme_action_label()
        if self._on_theme_change is not None:
            self._on_theme_change(self._theme_mode)
        self._refresh()

    def _refresh(self) -> None:
        with contextlib.suppress(RuntimeError):
            self.control.update()
