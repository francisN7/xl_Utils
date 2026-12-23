"""Moldura do passo de uma pergunta de plugin (ADR 0043, “Design aprovado”)."""

from collections.abc import Callable, Sequence
from pathlib import Path

import flet as ft

from xl_utils.ui import theme

MAX_WIDTH = 720
PADDING = 24
TRAIL = ("1 Arquivo ✓", "2 Opções", "3 Resultado")
CURRENT_STEP = 1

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


def missing_text(labels: Sequence[str]) -> str:
    """Frase do rodapé enquanto falta resposta."""
    if not labels:
        return ""
    if len(labels) == 1:
        return f"Falta responder: {labels[0]}."
    return f"Faltam {len(labels)} respostas."


class PluginStep:
    """Trilha, título, contexto, miolo com rolagem, aviso e rodapé."""

    def __init__(
        self,
        *,
        title: str,
        context: str,
        message: str,
        body: ft.Control,
        on_cancel: Click,
        on_continue: Click,
        max_width: int = MAX_WIDTH,
        cancel_label: str = "Cancelar",
        band: ft.Control | None = None,
        pager: ft.Control | None = None,
        context_control: ft.Text | None = None,
        wrap_footer: bool = False,
    ) -> None:
        """``band`` fica acima da rolagem e ``pager`` abaixo dela.

        ``context_control`` troca o contexto por um texto que o dono atualiza;
        ``wrap_footer`` deixa os botões quebrarem linha (rodapé sem “falta”).
        """
        self.cancel_button = ft.OutlinedButton(cancel_label, on_click=on_cancel)
        self.continue_button = ft.FilledButton("Continuar", on_click=on_continue)
        self.missing = ft.Text(
            "", size=theme.FONT_SM, color=theme.palette.MUTED, expand=True
        )
        self._error_text = ft.Text("", size=theme.FONT_SM, color=theme.palette.TEXT)
        self.error_box = ft.Container(
            content=self._error_text,
            border=ft.Border.all(1, theme.palette.RED),
            border_radius=8,
            padding=ft.Padding.symmetric(vertical=8, horizontal=12),
            visible=False,
        )

        header: list[ft.Control] = [
            _trail(),
            ft.Text(title, size=theme.FONT_TITLE, weight=ft.FontWeight.BOLD),
        ]
        if context_control is not None:
            header.append(context_control)
        elif context:
            header.append(
                ft.Text(context, size=theme.FONT_SM, color=theme.palette.MUTED)
            )
        if message:
            header.append(
                ft.Text(message, size=theme.FONT_SM, color=theme.palette.SUBTLE_TEXT)
            )
        self.scroller = ft.Column(
            controls=[body],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        footer = (
            ft.Row(
                controls=[self.cancel_button, self.continue_button],
                spacing=12,
                run_spacing=8,
                wrap=True,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            )
            if wrap_footer
            else ft.Row(
                controls=[self.cancel_button, self.missing, self.continue_button],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
        column = ft.Column(
            controls=[
                theme.menu_band(
                    ft.Container(
                        content=ft.Column(controls=header, spacing=6),
                        padding=ft.Padding.only(right=theme.TOP_MENU_RESERVE),
                    )
                ),
                *([band] if band is not None else []),
                self.scroller,
                *([pager] if pager is not None else []),
                self.error_box,
                ft.Divider(height=1, color=theme.palette.BORDER),
                footer,
            ],
            spacing=14,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self.control = ft.Container(
            content=ft.Container(content=column, max_width=max_width, padding=PADDING),
            alignment=ft.Alignment.TOP_CENTER,
            expand=True,
        )

    def set_missing(self, labels: Sequence[str]) -> None:
        """Diz o que falta e trava “Continuar” enquanto faltar."""
        self.missing.value = missing_text(labels)
        self.continue_button.disabled = bool(labels)

    def set_continue_label(self, label: str) -> None:
        self.continue_button.content = label

    def set_error(self, message: str) -> None:
        """Aviso acima do rodapé; texto vazio o esconde."""
        self._error_text.value = f"⚠ {message}" if message else ""
        self.error_box.visible = bool(message)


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


__all__ = ["MAX_WIDTH", "PADDING", "PluginStep", "context_line", "missing_text"]
