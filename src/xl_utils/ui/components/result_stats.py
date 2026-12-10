"""Números em destaque do resultado: valor grande com o rótulo embaixo."""

from collections.abc import Sequence
from dataclasses import dataclass

import flet as ft

from xl_utils.ui import theme


@dataclass(frozen=True, slots=True)
class Stat:
    """Um número do resumo e o que ele conta."""

    value: int
    label: str


class StatsRow:
    """Linha de números; fica escondida quando não há nenhum."""

    def __init__(self) -> None:
        self.control = ft.Row(controls=[], spacing=24, wrap=True, visible=False)

    def show(self, stats: Sequence[Stat]) -> None:
        """Troca os números exibidos; quem chama atualiza a tela."""
        self.control.controls = [_number(stat) for stat in stats]
        self.control.visible = bool(stats)


def _number(stat: Stat) -> ft.Control:
    return ft.Column(
        controls=[
            ft.Text(
                str(stat.value),
                size=theme.FONT_HERO,
                weight=ft.FontWeight.BOLD,
                color=theme.palette.TEXT,
            ),
            ft.Text(stat.label, size=theme.FONT_XS, color=theme.palette.SUBTLE_TEXT),
        ],
        spacing=0,
        tight=True,
    )
