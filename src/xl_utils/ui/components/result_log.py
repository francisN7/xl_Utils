"""Seção de log do resultado: últimas linhas, copiar log e copiar diagnóstico."""

from collections.abc import Callable, Sequence

import flet as ft

from xl_utils.shared.log import RunLog
from xl_utils.ui import theme

_LOG_MAX_HEIGHT = 160
_ACTIONS_HEIGHT = 40  # altura do IconButton do cabeçalho
# A tela mostra só as últimas linhas; “Copiar log” leva todas (lote longo).
LOG_VISIBLE_LINES = 200
COPY_FAILED = "Não foi possível copiar."


class LogSection:
    """Log da execução e diagnóstico, sem chamar ``update()`` por conta própria.

    ``page`` e ``refresh`` vêm do painel: a cópia precisa da página para o
    clipboard e de uma atualização agendada no loop para o aviso aparecer.
    """

    def __init__(
        self,
        *,
        page: Callable[[], ft.Page | None],
        refresh: Callable[[], None],
    ) -> None:
        self._get_page = page
        self._refresh = refresh
        self._lines: list[str] = []
        self._diagnostics = ""
        self._clipboard: ft.Clipboard | None = None

        self._copy_button = ft.IconButton(
            icon=ft.Icons.CONTENT_COPY,
            icon_size=16,
            tooltip="Copiar log",
            on_click=self.copy_log,
        )
        self._copy_diagnostics_button = ft.TextButton(
            "Copiar diagnóstico",
            icon=ft.Icons.BUG_REPORT,
            tooltip="Copiar versões, arquivos, opções e traceback",
            on_click=self.copy_diagnostics,
            style=ft.ButtonStyle(
                padding=ft.Padding.symmetric(horizontal=6, vertical=0),
                text_style=ft.TextStyle(size=theme.FONT_XS),
            ),
        )
        self._copy_note = ft.Text(
            "",
            size=theme.FONT_XS,
            color=theme.palette.MUTED,
            visible=False,
        )
        self._log = ft.Text(
            "",
            size=theme.FONT_XS,
            font_family="Consolas",
            color=theme.palette.SUBTLE_TEXT,
            selectable=True,
        )
        self._log_box = ft.Container(
            content=ft.Column(
                controls=[self._log],
                scroll=ft.ScrollMode.HIDDEN,
                expand=True,
            ),
            height=0,
            bgcolor=theme.palette.BACKGROUND_DEEP,
            border=ft.Border.all(1, theme.palette.BORDER),
            border_radius=8,
            padding=10,
        )
        self.control = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        # Altura da linha dos botões: “Log” fica ao lado deles
                        # mesmo com o aviso na linha de cima.
                        ft.Container(
                            content=ft.Text(
                                "Log",
                                size=theme.FONT_SM,
                                weight=ft.FontWeight.BOLD,
                                color=theme.palette.MUTED,
                            ),
                            height=_ACTIONS_HEIGHT,
                            alignment=ft.Alignment.CENTER_LEFT,
                        ),
                        ft.Row(
                            controls=[
                                self._copy_note,
                                self._copy_diagnostics_button,
                                self._copy_button,
                            ],
                            spacing=0,
                            run_spacing=0,
                            # No cartão estreito o aviso quebra em vez de
                            # empurrar o ícone para fora (S53).
                            wrap=True,
                            expand=True,
                            alignment=ft.MainAxisAlignment.END,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.END,
                ),
                self._log_box,
            ],
            spacing=4,
            # A caixa do log vai até a largura do cartão (S69).
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            visible=False,
        )

    @property
    def text(self) -> str:
        """Devolve o log inteiro, inclusive as linhas fora da tela."""
        return "\n".join(self._lines)

    @property
    def diagnostics(self) -> str:
        """Devolve o texto guardado para “Copiar diagnóstico”."""
        return self._diagnostics

    def set_diagnostics(self, text: str) -> None:
        """Guarda o texto usado por “Copiar diagnóstico”."""
        self._diagnostics = text

    def set_lines(self, log: RunLog | Sequence[str]) -> None:
        """Troca o log inteiro e esconde o aviso da última cópia."""
        if isinstance(log, RunLog):
            text = log.to_text()
        else:
            text = "\n".join(str(line) for line in log)
        self._lines = text.splitlines() if text else []
        self._copy_note.visible = False
        self._render()

    def append(self, line: str) -> None:
        """Acrescenta as linhas não vazias de ``line``."""
        self._lines.extend(part for part in str(line).splitlines() if part)
        self._render()

    def _render(self) -> None:
        """Mostra as últimas linhas: o custo por linha nova não cresce com o lote."""
        lines = self._lines
        hidden = len(lines) - LOG_VISIBLE_LINES
        shown = lines[-LOG_VISIBLE_LINES:] if hidden > 0 else lines
        if hidden > 0:
            shown = [f"… {hidden} linha(s) anteriores em “Copiar log”.", *shown]
        self._log.value = "\n".join(shown)
        self.control.visible = bool(lines)
        self._resize(len(shown))

    def _resize(self, lines: int) -> None:
        """Limita a altura do log para a prévia manter uma área útil."""
        self._log_box.height = min(28 + 18 * lines, _LOG_MAX_HEIGHT) if lines else 0

    def copy_log(self, _event=None) -> None:
        if self._lines:
            self._copy(self.text, "Log copiado.")

    def copy_diagnostics(self, _event=None) -> None:
        if self._diagnostics:
            self._copy(self._diagnostics, "Diagnóstico copiado.")

    def _copy(self, text: str, done: str) -> None:
        """Copia pelo clipboard do Flet (vale no desktop e no ``--web``)."""
        page = self._get_page()
        if page is None:
            self._copy_result(COPY_FAILED)
            return
        page.run_task(self._copy_async, page, text, done)

    async def _copy_async(self, page: ft.Page, text: str, done: str) -> None:
        try:
            if self._clipboard is None:
                self._clipboard = ft.Clipboard()
                page.services.append(self._clipboard)
            await self._clipboard.set(text)
        except Exception:  # o aviso diz que não copiou
            self._copy_result(COPY_FAILED)
            return
        self._copy_result(done)

    def _copy_result(self, message: str) -> None:
        self._copy_note.value = message
        self._copy_note.color = (
            theme.palette.ERROR_TEXT if message == COPY_FAILED else theme.palette.GREEN
        )
        self._copy_note.visible = True
        self._refresh()
