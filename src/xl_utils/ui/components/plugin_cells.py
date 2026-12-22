"""Células e linhas comuns às tabelas pedidas por plugins (revisão e grupos)."""

import flet as ft

from xl_utils.core.plugins.screens import Column
from xl_utils.core.text import cell_text
from xl_utils.ui import theme

# Largura mínima por tipo de coluna; sobrando espaço, cresce nesta proporção.
EDIT_WIDTH = 160
READ_WIDTH = 120
CHOICE_WIDTH = 160
BOOL_WIDTH = 80
LONG_TEXT = 30


def read_only(value: object, column: Column, *, wrap: bool) -> ft.Control:
    text = cell_text(value)
    if column.kind == "bool" and text:
        text = "Sim" if value else "Não"
    return ft.Text(
        text or "—",
        size=theme.FONT_SM,
        max_lines=None if wrap else 1,
        overflow=ft.TextOverflow.CLIP if wrap else ft.TextOverflow.ELLIPSIS,
        tooltip=text if not wrap and len(text) > LONG_TEXT // 2 else None,
    )


def row_box(content: ft.Control, *, selected: bool) -> ft.Container:
    return ft.Container(
        content=content,
        padding=ft.Padding.symmetric(vertical=4, horizontal=4),
        border=ft.Border.only(bottom=ft.BorderSide(1, theme.palette.BORDER)),
        bgcolor=row_color(selected),
    )


def row_color(selected: bool) -> str | None:
    return theme.palette.SELECTED_BG if selected else None


def minimum(column: Column) -> int:
    if column.kind == "bool":
        return BOOL_WIDTH
    if column.kind == "choice":
        return CHOICE_WIDTH
    return EDIT_WIDTH if column.editable else READ_WIDTH


def number(value: int) -> str:
    return f"{value:,}".replace(",", ".")


__all__ = [
    "LONG_TEXT",
    "minimum",
    "number",
    "read_only",
    "row_box",
    "row_color",
]
