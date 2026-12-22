"""Barra lateral Dracula própria, montada para alinhar ícones e rótulos."""

import contextlib
from collections.abc import Callable, Sequence
from typing import cast

import flet as ft

from xl_utils.shared import about
from xl_utils.shared.plugins.install import InstalledPlugin
from xl_utils.ui import theme
from xl_utils.ui.assets import asset_path
from xl_utils.ui.icons import plugin_icon
from xl_utils.ui.pages.registry import ToolPage

LOGO_SIZE = 36
HOME_ID = "home"
PLUGIN_PREFIX = "plugin:"
WAITING_TEXT = "Pergunta esperando"
DOT_SIZE = 10
WIDE_WIDTH = theme.SIDEBAR_WIDTH
COMPACT_WIDTH = theme.SIDEBAR_COMPACT_WIDTH
COMPACT_BREAKPOINT = theme.SIDEBAR_COMPACT_BREAKPOINT
is_compact_width = theme.is_compact_width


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
    """Barra lateral: Início, ferramentas, plugins instalados e rodapé.

    A lista rola inteira e o rodapé fica parado. Plugin tem o id
    ``plugin:<id>`` e pode mostrar o ponto de pergunta esperando.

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
        self._selected = selected
        # Ponto e nome de cada plugin; quem está com pergunta esperando.
        self._dots: dict[str, ft.Container] = {}
        self._plugin_names: dict[str, str] = {}
        self._waiting: set[str] = set()

        navigation = ft.Column(
            controls=[
                self._item(HOME_ID, ft.Icons.HOME, "Início"),
                *[self._item(tool.id, tool.icon, tool.label) for tool in tools],
            ],
            spacing=2,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
        self._navigation = navigation
        self._fixed_items = len(navigation.controls)

        self.control = ft.Container(
            content=ft.Column(
                controls=[
                    self._logo(),
                    navigation,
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

    def set_plugins(self, plugins: Sequence[InstalledPlugin]) -> None:
        """Refaz os itens de plugin, depois das nativas, em ordem de nome."""
        for page_id in self._plugin_names:
            del self._items[page_id]
        self._plugin_names.clear()
        self._dots.clear()
        controls = self._navigation.controls[: self._fixed_items]
        for plugin in sorted(plugins, key=lambda item: item.name.casefold()):
            controls.append(self._plugin_item(plugin))
        self._navigation.controls = controls
        self._waiting &= set(self._plugin_names)
        self._apply_compact(self._compact)
        for page_id in self._waiting:
            self._paint_waiting(page_id)
        self.select(self._selected)

    def set_waiting(self, page_id: str, waiting: bool) -> None:
        """Liga ou desliga o ponto de pergunta esperando de um plugin."""
        if page_id not in self._plugin_names:
            return
        if waiting:
            self._waiting.add(page_id)
        else:
            self._waiting.discard(page_id)
        self._paint_waiting(page_id)
        self._refresh()

    def _paint_waiting(self, page_id: str) -> None:
        self._dots[page_id].visible = page_id in self._waiting
        self._items[page_id][0].tooltip = self._tooltip(page_id)

    def _tooltip(self, page_id: str) -> str | None:
        name = self._plugin_names.get(page_id)
        if name is None:
            return self._items[page_id][2].value if self._compact else None
        # Plugin: o nome pode ter sido cortado, então a dica vale sempre.
        return f"{name} · {WAITING_TEXT}" if page_id in self._waiting else name

    def _plugin_item(self, plugin: InstalledPlugin) -> ft.Container:
        page_id = f"{PLUGIN_PREFIX}{plugin.id}"
        icon = plugin_icon(plugin.manifest.ui.icon if plugin.manifest else "")
        container = self._item(page_id, icon, plugin.name)
        _container, icon_control, label = self._items[page_id]
        label.max_lines = 1
        label.overflow = ft.TextOverflow.ELLIPSIS
        # Ponto no canto do ícone, igual na barra larga e no trilho.
        dot = ft.Container(
            content=ft.Semantics(
                label=WAITING_TEXT,
                content=ft.Container(
                    width=DOT_SIZE,
                    height=DOT_SIZE,
                    border_radius=999,
                    bgcolor=theme.palette.YELLOW,
                ),
            ),
            right=-1,
            top=-1,
            visible=False,
        )
        row = cast(ft.Row, container.content)
        row.controls[0] = ft.Stack(
            controls=[icon_control, dot],
            width=20,
            height=20,
            clip_behavior=ft.ClipBehavior.NONE,
        )
        self._plugin_names[page_id] = plugin.name
        self._dots[page_id] = dot
        return container

    def _apply_compact(self, compact: bool) -> None:
        self._compact = compact
        self.control.width = COMPACT_WIDTH if compact else WIDE_WIDTH
        alignment = (
            ft.MainAxisAlignment.CENTER if compact else ft.MainAxisAlignment.START
        )
        # No trilho a barra de rolagem comeria a largura dos ícones.
        self._navigation.scroll = (
            ft.ScrollMode.HIDDEN if compact else ft.ScrollMode.AUTO
        )
        for page_id, (container, _icon, label) in self._items.items():
            label.visible = not compact
            container.tooltip = self._tooltip(page_id)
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
        self._selected = page_id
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
