"""Área livre: a tela que o plugin desenha em Flet (ADR 0043).

O host dá a moldura, a paleta e a largura; o plugin devolve o controle e a
função que lê a resposta. O controle é ``object`` porque ``core`` não importa
Flet.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Protocol

from xl_utils.core.plugins.errors import PluginError


class ScreenContext(Protocol):
    """O que o host entrega a ``build``."""

    @property
    def palette(self) -> Mapping[str, str]:
        """Token → cor do tema atual; leia na hora de pintar."""
        ...

    @property
    def width(self) -> float:
        """Largura disponível para o miolo da tela."""
        ...


@dataclass(frozen=True, slots=True)
class CustomView:
    """O que ``build`` devolve.

    ``read`` é chamada no “Continuar”; ``ValueError`` mostra a mensagem e mantém
    a tela aberta.
    """

    control: object = field(repr=False)
    read: Callable[[], object] = field(repr=False)


@dataclass(frozen=True, slots=True)
class CustomScreen:
    """Tela em que o plugin desenha o miolo.

    ``build`` e ``read`` rodam no loop da UI: nada pesado neles.
    """

    title: str
    build: Callable[[ScreenContext], CustomView] = field(repr=False)
    message: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.title, str) or not self.title.strip():
            raise PluginError("screen_invalid", "Tela inválida: tela sem 'title'.")
        if not callable(self.build):
            raise PluginError(
                "screen_invalid", "Tela inválida: 'build' não é uma função."
            )


@dataclass(frozen=True, slots=True)
class CustomAnswer:
    """O que ``read`` devolveu; o host não confere o conteúdo."""

    value: object = field(repr=False)
