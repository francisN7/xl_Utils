"""Campos de formulário com rótulo que quebra linha (opções e telas de plugin)."""

import contextlib
from typing import Any

import flet as ft

from xl_utils.ui import theme


def labeled_field(label: str, control: ft.Control) -> ft.Control:
    """Rótulo acima do campo: o `label` flutuante do Flutter corta, este quebra."""
    return ft.Column(
        controls=[ft.Text(label, size=theme.FONT_SM), control],
        spacing=4,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )


def checkbox_row(label: str, value: bool) -> tuple[ft.Control, ft.Checkbox]:
    """Caixa sem rótulo + texto que quebra linha; clicar no texto alterna."""
    checkbox = ft.Checkbox(value=value)

    def toggle(_event: object) -> None:
        checkbox.value = not checkbox.value
        with contextlib.suppress(RuntimeError):
            checkbox.update()
        # O clique no texto conta como mudança, igual ao clique na caixa.
        handler: Any = checkbox.on_change  # o Flet tipa o handler como união
        if handler is not None:
            handler(_event)

    text = ft.Container(
        content=ft.Text(label, size=theme.FONT_SM),
        expand=True,
        padding=ft.Padding.only(top=10),
        on_click=toggle,
    )
    row = ft.Row(
        controls=[checkbox, text],
        spacing=4,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )
    return row, checkbox


__all__ = ["checkbox_row", "labeled_field"]
