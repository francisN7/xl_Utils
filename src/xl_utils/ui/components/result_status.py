"""Cabeçalho do resultado: ícone, status, detalhe e progresso da execução."""

import flet as ft

from xl_utils.shared.progress import ProgressEvent
from xl_utils.ui import theme


class StatusHeader:
    """Mostra o estado do painel; quem chama ``update()`` é o painel."""

    def __init__(self) -> None:
        self._icon = ft.Icon(ft.Icons.INFO_OUTLINE, color=theme.palette.MUTED, size=18)
        self._status = ft.Text(
            "Aguardando arquivo.",
            size=theme.FONT_SM,
            weight=ft.FontWeight.BOLD,
        )
        self._detail = ft.Text("", size=theme.FONT_SM, color=theme.palette.MUTED)
        self._progress_text = ft.Text(
            "",
            size=theme.FONT_XS,
            color=theme.palette.MUTED,
            visible=False,
        )
        self._progress_bar = ft.ProgressBar(
            value=0,
            bar_height=4,
            color=theme.palette.PURPLE,
            bgcolor=theme.palette.BORDER,
            visible=False,
        )
        self.status_row = ft.Row(
            controls=[
                self._icon,
                ft.Column(
                    controls=[self._status, self._detail],
                    spacing=0,
                    expand=True,
                ),
            ],
            spacing=10,
        )
        self.progress = ft.Column(
            controls=[self._progress_text, self._progress_bar],
            spacing=4,
        )

    @property
    def status(self) -> str:
        return str(self._status.value or "")

    @property
    def detail(self) -> str:
        return str(self._detail.value or "")

    def show(
        self, icon: ft.IconData, color: str, message: str, detail: str = ""
    ) -> None:
        """Troca ícone, cor, status e detalhe de uma vez."""
        self._icon.name = icon  # pyright: ignore[reportAttributeAccessIssue]  # bug do ícone (backlog)
        self._icon.color = color
        self._status.value = message
        self._detail.value = detail

    def set_detail(self, detail: str) -> None:
        self._detail.value = detail

    def start_progress(self, total: int) -> None:
        """Barra indeterminada antes do primeiro arquivo."""
        self._progress_bar.value = None
        self._progress_bar.visible = True
        self._progress_text.value = f"Arquivo 0 de {total}"
        self._progress_text.visible = True

    def show_stage(self, text: str, running: bool) -> None:
        """Etapa dentro de um arquivo: só o texto muda."""
        self._progress_text.value = text
        self._progress_text.visible = running

    def apply_progress(self, event: ProgressEvent, running: bool) -> None:
        """Barra e texto de um evento de arquivo (``start``, ``file_*``, ``done``)."""
        if event.kind in ("start", "file_started"):
            self._progress_bar.value = None
        else:
            self._progress_bar.value = event.value
        self._progress_bar.visible = running
        self._progress_text.value = event.text
        self._progress_text.visible = running

    def hide_progress(self) -> None:
        self._progress_bar.visible = False
        self._progress_text.visible = False
