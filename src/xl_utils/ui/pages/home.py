"""Tela inicial com um cartão por ferramenta nativa e por plugin válido."""

from collections.abc import Callable, Sequence

import flet as ft

from xl_utils.shared.plugins.install import InstalledPlugin
from xl_utils.ui import theme
from xl_utils.ui.icons import plugin_icon
from xl_utils.ui.pages.registry import TOOLS

CARD_HEIGHT = 200
# Em 200 px cabem título de duas linhas + quatro de descrição + atalho, sem
# linha cortada ao meio (medido no --web, S31). Mudar um pede medir de novo.
TITLE_MAX_LINES = 2
DESCRIPTION_MAX_LINES = 4
# Cartões por linha, de 12 colunas: 1 no celular, 2 a partir de 768 px, 3 a
# partir de 992 px e 4 só de 1400 px em diante. Com 4 abaixo disso o título
# saía cortado (S42f).
CARD_COLUMNS = {"sm": 12, "md": 6, "lg": 4, "xxl": 3}
HOME_TITLE = "O que você precisa fazer hoje?"


def tool_card(
    icon: ft.IconData,
    label: str,
    description: str,
    on_click: Callable[[], None],
) -> ft.Container:
    """Cartão do Início, igual para nativas e plugins."""
    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Container(
                            content=ft.Icon(icon, size=20, color=theme.palette.PURPLE),
                            bgcolor=theme.palette.ICON_BG,
                            border_radius=8,
                            padding=8,
                        ),
                        ft.Text(
                            label,
                            size=theme.FONT_MD,
                            weight=ft.FontWeight.BOLD,
                            expand=True,
                            # Quebra a linha; "…" só protege nome de plugin
                            # que não cabe em duas linhas.
                            max_lines=TITLE_MAX_LINES,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            tooltip=label,
                        ),
                        ft.Icon(
                            ft.Icons.ARROW_FORWARD, size=16, color=theme.palette.MUTED
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                # O Flutter só põe "…" com max_lines; o container recortado
                # segura títulos longos sem invadir o atalho.
                ft.Container(
                    content=ft.Text(
                        description,
                        size=theme.FONT_SM,
                        color=theme.palette.MUTED,
                        max_lines=DESCRIPTION_MAX_LINES,
                        overflow=ft.TextOverflow.ELLIPSIS,
                        tooltip=description,
                    ),
                    expand=True,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                ),
                ft.Text(
                    "Abrir ferramenta →",
                    size=theme.FONT_SM,
                    weight=ft.FontWeight.BOLD,
                    color=theme.palette.PURPLE,
                ),
            ],
            spacing=10,
            expand=True,
        ),
        on_click=lambda _event: on_click(),
        bgcolor=theme.palette.SURFACE,
        border=ft.Border.all(1, theme.palette.BORDER),
        border_radius=12,
        padding=16,
        height=CARD_HEIGHT,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        ink=True,
        col=CARD_COLUMNS,  # pyright: ignore[reportArgumentType]  # dict de str é aceito
    )


class HomePage:
    """Hub com as nativas e os plugins válidos.

    ``control`` é refeito inteiro a cada ``set_plugins``: mudar a grade de um
    Início fora da tela deixa o cliente Flet fora de sincronia (cartões
    duplicados, ``IndexError``). Quem mostra o Início lê ``control`` na hora.
    """

    def __init__(
        self,
        on_open: Callable[[str], None],
        on_open_plugin: Callable[[str], None] | None = None,
        on_scroll: Callable[[ft.OnScrollEvent], None] | None = None,
    ) -> None:
        self._on_open = on_open
        self._on_open_plugin = on_open_plugin
        self._on_scroll = on_scroll
        self._plugins: tuple[InstalledPlugin, ...] = ()
        self.control = self._build()

    def set_plugins(self, plugins: Sequence[InstalledPlugin]) -> None:
        """Refaz o Início com os plugins válidos depois das nativas, por nome.

        Só lê o manifesto: nenhum código do plugin é importado (ADR 0024).
        """
        self._plugins = tuple(sorted(plugins, key=lambda item: item.name.casefold()))
        self.control = self._build()

    def _build(self) -> ft.Container:
        cards: list[ft.Control] = [
            tool_card(
                tool.icon,
                tool.label,
                tool.description,
                lambda tool_id=tool.id: self._on_open(tool_id),
            )
            for tool in TOOLS
        ]
        cards.extend(
            tool_card(
                plugin_icon(plugin.manifest.ui.icon if plugin.manifest else ""),
                plugin.name,
                plugin.manifest.description if plugin.manifest else "",
                lambda plugin_id=plugin.id: self._open_plugin(plugin_id),
            )
            for plugin in self._plugins
        )
        return ft.Container(
            content=ft.Column(
                controls=[  # pyright: ignore[reportArgumentType]  # lista de tipos mistos
                    # Cabeçalho reserva a faixa do menu do topo, como as
                    # demais páginas; a grade abaixo mantém a largura toda.
                    theme.menu_band(
                        ft.Container(
                            content=ft.Column(
                                controls=[
                                    ft.Text(
                                        HOME_TITLE,
                                        size=theme.FONT_HERO,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    ft.Text(
                                        "Escolha uma ferramenta. O estado de "
                                        "cada uma é preservado enquanto você "
                                        "navega.",
                                        size=theme.FONT_SM,
                                        color=theme.palette.MUTED,
                                    ),
                                ],
                                spacing=4,
                            ),
                            padding=ft.Padding.only(right=theme.TOP_MENU_RESERVE),
                        )
                    ),
                    ft.ResponsiveRow(
                        controls=cards,
                        spacing=12,
                        run_spacing=12,
                        alignment=ft.MainAxisAlignment.START,
                    ),
                    ft.Text(
                        "Toda leitura passa pelo pipeline de texto seguro: nada de "
                        "notação científica, zeros perdidos ou emojis.",
                        size=theme.FONT_XS,
                        color=theme.palette.MUTED,
                        italic=True,
                    ),
                ],
                spacing=20,
                scroll=ft.ScrollMode.HIDDEN,
                on_scroll=self._on_scroll,
                expand=True,
            ),
            padding=24,
            expand=True,
        )

    def _open_plugin(self, plugin_id: str) -> None:
        if self._on_open_plugin is not None:
            self._on_open_plugin(plugin_id)


def build_home(on_open: Callable[[str], None]) -> ft.Control:
    """Monta o hub só com as nativas (uso sem plugins, como nos testes)."""
    return HomePage(on_open).control
