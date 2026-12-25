"""Etiqueta de situação do cabeçalho das ferramentas (ADR 0003, adendo S64)."""

import enum
from typing import NamedTuple

import flet as ft

from xl_utils.ui import theme
from xl_utils.ui.components.result_panel import PanelKind


class BadgeState(enum.Enum):
    """Texto de cada situação; sem situação a etiqueta some."""

    READY = "Pronto"
    LOADING = "Lendo"
    RUNNING = "Executando"
    CANCELLING = "Cancelando"
    CANCELLED = "Cancelado"
    FAILED = "Falhou"
    WARNING = "Atenção"
    UNSAVED = "Falta salvar"
    SAVING = "Salvando"
    SAVED = "Salvo"
    SAVE_FAILED = "Falha ao salvar"
    BROKEN = "Com erro"


def badge_state(
    *,
    blocked: bool,
    kind: PanelKind,
    reason: str,
    cancelling: bool,
    save_failed: bool,
    ready: bool,
    loading: bool,
    unknown_format: bool,
    previous: BadgeState | None,
) -> BadgeState | None:
    """Situação a mostrar, a partir do painel e do estado “ocupado”.

    ``blocked`` vence tudo. ``running`` sem ``reason`` é o instante entre o
    painel mudar e o ocupado ser ligado: fica a situação anterior.
    """
    if blocked:
        return BadgeState.BROKEN
    if kind == "running":
        if reason == "run":
            return BadgeState.CANCELLING if cancelling else BadgeState.RUNNING
        return BadgeState.SAVING if reason else previous
    if kind in ("idle", "info") and loading:
        return BadgeState.LOADING
    if kind == "idle":
        if unknown_format:
            return BadgeState.WARNING
        return BadgeState.READY if ready else None
    if kind == "ready":
        return BadgeState.SAVE_FAILED if save_failed else BadgeState.UNSAVED
    return {
        "info": BadgeState.WARNING,
        "success": BadgeState.SAVED,
        "cancelled": BadgeState.CANCELLED,
        "error": BadgeState.FAILED,
    }[kind]


class _Look(NamedTuple):
    """Nomes dos tokens da paleta e o ícone; sem ícone, o anel gira."""

    color: str
    background: str
    border: str
    icon: ft.IconData | None


def _ok(icon: ft.IconData) -> _Look:
    return _Look("GREEN", "SUCCESS_BG", "SUCCESS_BORDER", icon)


def _error() -> _Look:
    return _Look("RED", "ERROR_BG", "RED", ft.Icons.ERROR_OUTLINE)


_WORKING = _Look("YELLOW", "SURFACE", "YELLOW", None)

_LOOKS: dict[BadgeState, _Look] = {
    BadgeState.READY: _ok(ft.Icons.CHECK),
    BadgeState.LOADING: _WORKING,
    BadgeState.RUNNING: _WORKING,
    BadgeState.CANCELLING: _WORKING,
    BadgeState.CANCELLED: _Look("YELLOW", "SURFACE", "YELLOW", ft.Icons.CANCEL),
    BadgeState.FAILED: _error(),
    BadgeState.WARNING: _Look("CYAN", "INFO_BG", "CYAN", ft.Icons.INFO_OUTLINE),
    BadgeState.UNSAVED: _Look("PURPLE", "SELECTED_BG", "PURPLE", ft.Icons.SAVE_ALT),
    BadgeState.SAVING: _WORKING,
    BadgeState.SAVED: _ok(ft.Icons.CHECK),
    BadgeState.SAVE_FAILED: _error(),
    BadgeState.BROKEN: _error(),
}


class ToolBadge:
    """Pílula com ícone e texto; o anel gira enquanto há trabalho."""

    def __init__(self) -> None:
        self.state: BadgeState | None = None
        # Pedido do sistema por menos movimento: o anel vira ampulheta parada.
        self.still = False
        self._icon = ft.Icon(ft.Icons.CHECK, size=14)
        self._ring = ft.ProgressRing(width=12, height=12, stroke_width=2)
        self._text = ft.Text("", size=theme.FONT_XS, weight=ft.FontWeight.BOLD)
        self.control = ft.Container(
            content=ft.Row(
                controls=[self._icon, self._ring, self._text], spacing=5, tight=True
            ),
            border_radius=999,
            padding=ft.Padding.symmetric(vertical=5, horizontal=10),
            visible=False,
        )

    @property
    def text(self) -> str:
        return self.state.value if self.state else ""

    @property
    def spinning(self) -> bool:
        return self.state is not None and _LOOKS[self.state].icon is None

    def show(self, state: BadgeState | None) -> bool:
        """Desenha a situação; ``False`` se nada mudou."""
        if state == self.state:
            return False
        self.state = state
        self._paint()
        return True

    def keep_still(self) -> None:
        """Passa a não girar, inclusive a situação já na tela."""
        self.still = True
        self._paint()

    def _paint(self) -> None:
        state = self.state
        self.control.visible = state is not None
        if state is None:
            return
        look = _LOOKS[state]
        color = getattr(theme.palette, look.color)
        spin = look.icon is None and not self.still
        self._ring.visible = spin
        self._ring.color = color
        self._icon.visible = not spin
        self._icon.icon = look.icon or ft.Icons.HOURGLASS_EMPTY
        self._icon.color = color
        self._text.value = state.value
        self._text.color = color
        self.control.bgcolor = getattr(theme.palette, look.background)
        self.control.border = ft.Border.all(1, getattr(theme.palette, look.border))
