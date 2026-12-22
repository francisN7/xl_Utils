"""Área livre: a caixa em que o plugin desenha o miolo (ADR 0043)."""

import dataclasses
from collections.abc import Callable, Mapping

import flet as ft

from xl_utils.core.plugins.custom_screen import CustomScreen, CustomView
from xl_utils.ui import theme

BOX_MARGIN = 12
BOX_PADDING = 12
EMPTY_TEXT = "O plugin não mostrou nada nesta tela."


class HostContext:
    """``ScreenContext``: paleta e largura lidas na hora."""

    def __init__(self, width: Callable[[], float]) -> None:
        self._width = width

    @property
    def palette(self) -> Mapping[str, str]:
        return dataclasses.asdict(theme.palette)

    @property
    def width(self) -> float:
        return self._width()


class FreeArea:
    """Monta a tela do plugin; ``view.read`` é chamado pelo host."""

    def __init__(
        self, screen: CustomScreen, plugin_name: str, width: Callable[[], float]
    ) -> None:
        view = screen.build(HostContext(width))
        if not isinstance(view, CustomView):
            raise TypeError("build() não devolveu CustomView")
        content = view.control
        if content is not None and not isinstance(content, ft.Control):
            raise TypeError("CustomView.control não é um controle Flet")
        self.view = view
        self.control = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(
                                ft.Icons.EXTENSION,
                                size=16,
                                color=theme.palette.MUTED,
                            ),
                            ft.Text(
                                f"Tela do plugin {plugin_name}",
                                size=theme.FONT_XS,
                                color=theme.palette.MUTED,
                                expand=True,
                            ),
                        ],
                        spacing=6,
                    ),
                    content
                    if content is not None
                    else ft.Text(
                        EMPTY_TEXT, size=theme.FONT_SM, color=theme.palette.MUTED
                    ),
                ],
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            border=ft.Border.all(1, theme.palette.BORDER),
            border_radius=10,
            bgcolor=theme.palette.SURFACE,
            padding=BOX_PADDING,
            margin=ft.Margin.symmetric(horizontal=BOX_MARGIN),
        )


__all__ = ["BOX_MARGIN", "BOX_PADDING", "EMPTY_TEXT", "FreeArea", "HostContext"]
