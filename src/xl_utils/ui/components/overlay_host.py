"""Área que cobre a página para um painel temporário (opções e prévia)."""

import contextlib

import flet as ft

from xl_utils.ui import theme


class OverlayHost:
    """Área que cobre o conteúdo da página e hospeda um painel temporário."""

    def __init__(self) -> None:
        self._slot = ft.Container(expand=True)
        self.control = ft.Container(
            content=self._slot,
            visible=False,
            bgcolor=theme.palette.BACKGROUND,
            expand=True,
            on_click=lambda _event: None,
        )

    def mount(self, content: ft.Control) -> None:
        """Deixa o painel na árvore para acompanhar a troca de tema."""
        self._slot.content = content

    def show(self) -> None:
        """Exibe o painel sobre o restante da página."""
        self.control.visible = True
        self._refresh()

    def hide(self) -> None:
        """Devolve a página ao estado normal."""
        self.control.visible = False
        self._refresh()

    def refresh(self) -> None:
        """Reenvia o painel ao cliente (o conteúdo mudou com ele visível)."""
        self._refresh()

    def _refresh(self) -> None:
        with contextlib.suppress(RuntimeError):
            self.control.update()
