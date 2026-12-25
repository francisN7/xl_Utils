"""Cartão e modelo dividido das páginas de ferramenta.

Servem às ferramentas nativas (``ToolLayout``) e à página desenhada pelo plugin.
"""

from collections.abc import Sequence

import flet as ft

from xl_utils.ui import responsive, theme

# Abaixo desta largura de janela os dois lados do ``split`` empilham.
SPLIT_BREAKPOINT = 700


def card(
    title: str,
    content: ft.Control,
    *,
    expand: int | None = None,
) -> ft.Container:
    """Bloco com título sobre a superfície do tema."""
    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(
                    title,
                    size=theme.FONT_SM,
                    weight=ft.FontWeight.BOLD,
                    color=theme.palette.CHIP_TEXT,
                ),
                content,
            ],
            spacing=10,
            expand=True,
        ),
        padding=16,
        bgcolor=theme.palette.SURFACE,
        border=ft.Border.all(1, theme.palette.BORDER),
        border_radius=12,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        expand=expand,
    )


def split(
    left: ft.Control | Sequence[ft.Control],
    right: ft.Control | Sequence[ft.Control],
) -> ft.Row:
    """Duas colunas de mesma largura, cada uma com a própria rolagem.

    Em janela estreita os lados empilham, com uma rolagem só.
    """
    row = ft.Row(
        controls=[_side(left), _side(right)],
        spacing=16,
        # Vão entre os lados quando empilhados.
        run_spacing=16,
        expand=True,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    return responsive.register(row, SPLIT_BREAKPOINT, _stack_sides)


def _stack_sides(row: ft.Row, narrow: bool) -> None:
    row.wrap = narrow
    row.scroll = ft.ScrollMode.HIDDEN if narrow else None
    for side in row.controls:
        # O plugin recebe o Row (``ctx.split``) e pode acrescentar outro filho.
        if not isinstance(side, ft.Column):
            continue
        side.expand = None if narrow else 1
        side.scroll = None if narrow else ft.ScrollMode.HIDDEN
        side.width = responsive.FULL_WIDTH if narrow else None


def _side(content: ft.Control | Sequence[ft.Control]) -> ft.Column:
    return ft.Column(
        controls=[content] if isinstance(content, ft.Control) else list(content),
        spacing=16,
        expand=1,
        scroll=ft.ScrollMode.HIDDEN,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )


__all__ = ["card", "split"]
