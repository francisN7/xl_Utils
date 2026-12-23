"""Página desenhada pelo plugin: o corpo da ferramenta em Flet (ADR 0044).

O host segue dono da moldura (título, Voltar, Executar, anexos, resultado e
gravação); ``page(ctx)`` devolve o corpo e a função que lê as opções. Os
controles são ``object`` porque ``core`` não importa Flet.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol


class PageContext(Protocol):
    """O que o host entrega a ``page``; os valores são lidos na hora."""

    @property
    def palette(self) -> Mapping[str, str]:
        """Token → cor do tema atual."""
        ...

    @property
    def width(self) -> float:
        """Largura disponível para o corpo da página."""
        ...

    @property
    def inputs(self) -> Mapping[str, Path]:
        """Chave de ``[[ui.inputs]]`` → arquivo anexado agora."""
        ...

    @property
    def files(self) -> tuple[Path, ...]:
        """Arquivos anexados agora."""
        ...

    @property
    def attachments(self) -> object:
        """Anexos, abas e ``note``, sem cartão; leia durante ``page``."""
        ...

    @property
    def result(self) -> object:
        """Painel de resultado, sem cartão; leia durante ``page``."""
        ...

    def card(self, title: str, control: object) -> object:
        """O cartão das ferramentas nativas."""
        ...

    def split(self, left: object, right: object) -> object:
        """Modelo dividido; cada lado aceita um controle ou uma lista."""
        ...


@dataclass(frozen=True, slots=True)
class PageView:
    """O que ``page`` devolve.

    ``read`` é chamada no Executar e devolve o ``request.options``;
    ``ValueError`` mostra a mensagem. ``changed`` roda quando anexo ou aba muda.
    Todas rodam no loop da UI: nada pesado nelas.
    """

    control: object = field(repr=False)
    read: Callable[[], Mapping[str, object]] = field(repr=False)
    changed: Callable[[], None] | None = field(default=None, repr=False)


__all__ = ["PageContext", "PageView"]
