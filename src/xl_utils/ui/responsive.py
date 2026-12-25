"""Controles que se rearrumam em janela estreita (ADR 0037).

Cada controle registra a largura de corte e a função que o ajusta. A troca muda só
propriedades: mover um filho de pai dessincroniza o cliente. Num ``Row`` com
``wrap=True``, o filho direto tem ``expand=None``, nunca ``False``: o cliente lê
``False`` como flex 0 e a janela fica cinza.
"""

import weakref
from collections.abc import Callable

import flet as ft

# Largura que o ``Wrap`` corta na largura útil: o filho ocupa a linha inteira.
FULL_WIDTH = 10000

_width: float | None = None
_rules: list[tuple[weakref.ref, float, Callable]] = []


def is_narrow(breakpoint_width: float, width: float | None) -> bool:
    """Diz se ``width`` fica abaixo do corte; sem largura, a janela é larga."""
    return width is not None and width < breakpoint_width


def register[C: ft.Control](
    control: C,
    breakpoint_width: float,
    apply: Callable[[C, bool], None],
) -> C:
    """Aplica o modo atual em ``control`` e o mantém nas próximas trocas.

    ``apply(control, estreito)`` não pode guardar o controle: o registro é fraco.
    """
    _rules[:] = [rule for rule in _rules if rule[0]() is not None]
    _rules.append((weakref.ref(control), breakpoint_width, apply))
    apply(control, is_narrow(breakpoint_width, _width))
    return control


def set_width(width: float | None) -> bool:
    """Guarda a largura da janela e diz se algum controle mudou de modo."""
    global _width
    previous, _width = _width, width
    changed = False
    for ref, breakpoint_width, apply in _rules:
        control = ref()
        narrow = is_narrow(breakpoint_width, width)
        if control is None or narrow == is_narrow(breakpoint_width, previous):
            continue
        apply(control, narrow)
        changed = True
    return changed


__all__ = ["FULL_WIDTH", "is_narrow", "register", "set_width"]
