"""Diálogo “Sobre”: versão, autor, tema, licença, ajuda e ambiente do app.

Abre pela versão no rodapé da sidebar. Os controles nascem a cada abertura,
com os tokens do tema atual: trocar o tema não precisa repintar o diálogo.
"""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from xl_utils.shared import about
from xl_utils.shared.system import open_url
from xl_utils.ui import theme
from xl_utils.ui.components.sidebar import logo_mark

DIALOG_WIDTH = 340
# Folga entre o diálogo e a borda da janela; em 125% a largura fixa cortava.
DIALOG_MARGIN = 96
DIALOG_MIN_WIDTH = 240


class AboutDialog:
    """Monta e mostra o Sobre; os links abrem no navegador padrão."""

    def __init__(self, opener: Callable[[str], bool] = open_url) -> None:
        self._open = opener
        self._dialog: ft.AlertDialog | None = None

    @property
    def dialog(self) -> ft.AlertDialog | None:
        """Diálogo aberto por último (ou ``None``)."""
        return self._dialog

    def open(self, page: ft.Page) -> None:
        """Mostra o Sobre com a largura que cabe na janela atual."""
        self._dialog = ft.AlertDialog(
            modal=False,
            content=ft.Container(
                content=ft.Column(
                    controls=[
                        _header(),
                        _row("Autor", ft.Text(about.AUTHOR, size=theme.FONT_SM)),
                        _row("Tema", ft.Text(about.THEME_CREDIT, size=theme.FONT_SM)),
                        _row(
                            "Licença", self._link(about.LICENSE_ID, about.LICENSE_URL)
                        ),
                        _row("Ajuda", self._link(about.HELP_LABEL, about.HELP_URL)),
                        _row(
                            "Ambiente",
                            ft.Text(about.runtime_label(), size=theme.FONT_SM),
                        ),
                    ],
                    spacing=8,
                    tight=True,
                ),
                width=_dialog_width(page),
            ),
            actions=[
                ft.TextButton("Fechar", on_click=lambda _event: self.close(page)),
                ft.FilledButton(
                    "Abrir no GitHub",
                    icon=ft.Icons.OPEN_IN_NEW,
                    on_click=lambda _event: self.open_repository(),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(self._dialog)

    def open_repository(self) -> bool:
        """Abre o repositório no navegador padrão."""
        return self._open(about.REPO_URL)

    def open_license(self) -> bool:
        """Abre o texto da licença no GitHub."""
        return self._open(about.LICENSE_URL)

    def open_help(self) -> bool:
        """Abre a ajuda de uso no site."""
        return self._open(about.HELP_URL)

    def close(self, page: ft.Page) -> None:
        """Fecha o diálogo aberto."""
        if self._dialog is not None:
            page.pop_dialog()

    def _link(self, label: str, url: str) -> ft.Control:
        return ft.TextButton(
            label,
            tooltip=url,
            on_click=lambda _event: self._open(url),
            style=ft.ButtonStyle(
                padding=ft.Padding.only(left=4),
                color=theme.palette.PURPLE,
                text_style=ft.TextStyle(
                    size=theme.FONT_SM,
                    decoration=ft.TextDecoration.UNDERLINE,
                ),
            ),
        )


def _header() -> ft.Control:
    return ft.Container(
        content=ft.Row(
            controls=[
                logo_mark(),
                ft.Column(
                    controls=[
                        ft.Text(
                            about.APP_NAME,
                            size=theme.FONT_TITLE,
                            weight=ft.FontWeight.BOLD,
                            color=theme.palette.TEXT,
                        ),
                        ft.Text(
                            f"Versão {about.app_version()}",
                            size=theme.FONT_XS,
                            color=theme.palette.MUTED,
                        ),
                    ],
                    spacing=0,
                    tight=True,
                ),
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding.only(bottom=8),
    )


def _row(label: str, value: ft.Control) -> ft.Control:
    return ft.Row(
        controls=[
            ft.Text(label, size=theme.FONT_SM, color=theme.palette.MUTED),
            value,
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def _dialog_width(page: ft.Page) -> int:
    """Largura que cabe na janela atual, sem passar de ``DIALOG_WIDTH``."""
    width = getattr(page, "width", None) or DIALOG_WIDTH + DIALOG_MARGIN
    return int(max(DIALOG_MIN_WIDTH, min(DIALOG_WIDTH, width - DIALOG_MARGIN)))
