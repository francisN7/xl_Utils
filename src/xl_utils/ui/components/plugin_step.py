"""Moldura do passo de uma pergunta de plugin (ADR 0043, “Design aprovado”)."""

from collections.abc import Callable, Sequence
from pathlib import Path

import flet as ft

from xl_utils.shared.progress import ProgressEvent
from xl_utils.ui import theme

MAX_WIDTH = 720
WIDE_WIDTH = 1200
PADDING = 24
TRAIL = ("1 Arquivo ✓", "2 Opções", "3 Resultado")
CURRENT_STEP = 1
WORKING = "Trabalhando…"

Click = Callable[[object], None]


def context_line(files: Sequence[Path], rows: int | None) -> str:
    """“arquivo · N linhas”; sem leitura, só o arquivo."""
    if not files:
        return ""
    name = files[0].name if len(files) == 1 else f"{len(files)} arquivos"
    if rows is None:
        return name
    unit = "linha" if rows == 1 else "linhas"
    return f"{name} · {rows:,} {unit}".replace(",", ".")


class WaitStatus:
    """Andamento entre uma resposta e a próxima tela (ADR 0043, adendo S59)."""

    def __init__(self) -> None:
        self._stage = ""
        self._still = False
        self.text = ft.Text(WORKING, size=theme.FONT_XS, color=theme.palette.MUTED)
        self.bar = ft.ProgressBar(
            value=None,
            bar_height=4,
            color=theme.palette.PURPLE,
            bgcolor=theme.palette.BORDER,
            semantics_label="Andamento",
        )
        # O leitor de tela anuncia a etapa, não a contagem item a item.
        self.semantics = ft.Semantics(
            content=self.text,
            label=WORKING,
            live_region=True,
            exclude_semantics=True,
        )
        self.control = ft.Column(
            controls=[self.semantics, self.bar], spacing=4, visible=False
        )

    def show(self, still: bool) -> None:
        """``still`` (menos movimento) troca a barra indeterminada só pelo texto."""
        self._still = still
        self.bar.visible = self.bar.value is not None or not still
        self.control.visible = True

    def apply(self, event: ProgressEvent) -> bool:
        """Aplica um evento da execução; diz se algo mudou na tela."""
        if event.kind == "stage":
            self._stage = event.line
            return self._set(event.line or WORKING, event.line or WORKING, None)
        if event.kind == "file_started":
            self._stage = ""
            return self._set(event.text, event.text, None)
        if event.kind != "file_done":
            return False
        label = self._stage or WORKING
        if not event.total > 0 or event.completed >= event.total:
            return self._set(label, label, None)
        count = f"{event.completed:,} de {event.total:,}".replace(",", ".")
        text = f"{self._stage} · {count}" if self._stage else event.text
        return self._set(text, label, event.value)

    def _set(self, text: str, label: str, value: float | None) -> bool:
        if (self.text.value, self.bar.value) == (text, value):
            return False
        self.text.value = text
        self.semantics.label = label
        self.bar.value = value
        self.bar.visible = value is not None or not self._still
        return True


class PluginStep:
    """Trilha, título, contexto, miolo, aviso e rodapé."""

    def __init__(
        self,
        *,
        title: str,
        context: str,
        message: str,
        body: ft.Control,
        on_cancel: Click,
        on_continue: Click,
        wide: bool = False,
    ) -> None:
        """``wide`` dá 1200 px e entrega a rolagem do miolo ao plugin."""
        self.cancel_button = ft.OutlinedButton("Cancelar", on_click=on_cancel)
        self.continue_button = ft.FilledButton("Continuar", on_click=on_continue)
        self._error_text = ft.Text("", size=theme.FONT_SM, color=theme.palette.TEXT)
        self.error_box = ft.Container(
            content=self._error_text,
            border=ft.Border.all(1, theme.palette.RED),
            border_radius=8,
            padding=ft.Padding.symmetric(vertical=8, horizontal=12),
            visible=False,
        )

        self.wait = WaitStatus()

        header: list[ft.Control] = [
            _trail(),
            ft.Text(title, size=theme.FONT_TITLE, weight=ft.FontWeight.BOLD),
        ]
        if context:
            header.append(
                ft.Text(context, size=theme.FONT_SM, color=theme.palette.MUTED)
            )
        if message:
            header.append(
                ft.Text(message, size=theme.FONT_SM, color=theme.palette.SUBTLE_TEXT)
            )
        if wide:
            body.expand = True
        self.middle = ft.Column(
            controls=[body],
            scroll=None if wide else ft.ScrollMode.AUTO,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        footer = ft.Row(
            controls=[self.cancel_button, self.continue_button],
            spacing=12,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        column = ft.Column(
            controls=[
                theme.menu_band(
                    ft.Container(
                        content=ft.Column(controls=header, spacing=6),
                        padding=ft.Padding.only(right=theme.TOP_MENU_RESERVE),
                    )
                ),
                self.middle,
                self.error_box,
                self.wait.control,
                ft.Divider(height=1, color=theme.palette.BORDER),
                footer,
            ],
            spacing=14,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self.control = ft.Container(
            content=ft.Container(
                content=column,
                max_width=WIDE_WIDTH if wide else MAX_WIDTH,
                padding=PADDING,
            ),
            alignment=ft.Alignment.TOP_CENTER,
            expand=True,
        )

    def set_error(self, message: str) -> None:
        """Aviso acima do rodapé; texto vazio o esconde."""
        self._error_text.value = f"⚠ {message}" if message else ""
        self.error_box.visible = bool(message)

    def show_waiting(self, still: bool) -> None:
        """Mostra o andamento e apaga só o “Continuar”; o miolo não muda."""
        self.wait.show(still)
        self.continue_button.disabled = True


def _trail() -> ft.Control:
    parts: list[ft.Control] = []
    for index, label in enumerate(TRAIL):
        current = index == CURRENT_STEP
        if index:
            parts.append(
                ft.Text("→", size=theme.FONT_XS, color=theme.palette.MUTED),
            )
        parts.append(
            ft.Text(
                label,
                size=theme.FONT_XS,
                weight=ft.FontWeight.BOLD if current else None,
                color=theme.palette.PURPLE if current else theme.palette.MUTED,
            )
        )
    return ft.Row(controls=parts, spacing=6, wrap=True)


__all__ = [
    "MAX_WIDTH",
    "PADDING",
    "WIDE_WIDTH",
    "PluginStep",
    "WaitStatus",
    "context_line",
]
