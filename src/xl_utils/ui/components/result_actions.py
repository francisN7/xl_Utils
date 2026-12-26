"""Ações do resultado: salvar (local, ``output/`` ou Drive), caminho e abrir."""

from collections.abc import Callable
from pathlib import Path

import flet as ft

from xl_utils.shared.system import open_folder, open_url
from xl_utils.ui import theme

Action = Callable[[], None] | None


class SaveActions:
    """Botões de salvar e de abrir o que foi gravado; sem ``update()`` próprio.

    Os controles ficam em pontos diferentes do painel: ``path`` (caminho),
    ``save_row`` (botões de salvar) e ``links_row`` (abrir pasta ou Drive).
    """

    def __init__(
        self,
        *,
        on_save: Action = None,
        on_save_output: Action = None,
        on_save_drive: Action = None,
        on_retry: Action = None,
    ) -> None:
        self._on_save = on_save
        self._on_save_output = on_save_output
        self._on_save_drive = on_save_drive
        self._on_retry = on_retry
        self._output: Path | None = None
        self._drive_link = ""

        self.path = ft.Text(
            "",
            size=theme.FONT_XS,
            font_family="Consolas",
            color=theme.palette.CYAN,
            selectable=True,
            visible=False,
        )
        self._open_button = ft.OutlinedButton(
            "Abrir pasta",
            icon=ft.Icons.FOLDER_OPEN,
            on_click=self._open_folder,
            visible=False,
        )
        self._save_button = ft.FilledButton(
            "Salvar",
            icon=ft.Icons.SAVE,
            on_click=self._save,
        )
        self._save_output_button = ft.OutlinedButton(
            "Salvar em output/",
            icon=ft.Icons.FOLDER,
            on_click=self._save_output,
        )
        self._save_drive_button = ft.OutlinedButton(
            "Salvar no Drive",
            icon=ft.Icons.CLOUD_UPLOAD,
            on_click=self._save_drive,
            visible=False,
        )
        self._drive_link_button = ft.OutlinedButton(
            "Abrir no Drive",
            icon=ft.Icons.OPEN_IN_NEW,
            on_click=self._open_drive_link,
            visible=False,
        )
        self._retry_button = ft.OutlinedButton(
            "Executar de novo",
            icon=ft.Icons.REPLAY,
            on_click=self._retry,
            visible=False,
        )
        self.save_row = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        self._save_button,
                        self._save_drive_button,
                        self._save_output_button,
                    ],
                    spacing=8,
                    wrap=True,
                ),
                ft.Text(
                    "Nada é gravado até você escolher o destino.",
                    size=theme.FONT_XS,
                    color=theme.palette.MUTED,
                ),
            ],
            spacing=4,
            visible=False,
        )
        self.links_row = ft.Row(
            controls=[self._open_button, self._drive_link_button, self._retry_button],
            alignment=ft.MainAxisAlignment.START,
            spacing=8,
        )

    def clear(self, *, save: bool = False) -> None:
        """Esconde caminho e links da execução anterior; ``save`` mostra os botões."""
        self._output = None
        self.path.value = ""
        self.path.visible = False
        self._open_button.visible = False
        self._drive_link = ""
        self._drive_link_button.visible = False
        self._retry_button.visible = False
        self.save_row.visible = save

    def show_retry(self) -> None:
        """Mostra “Executar de novo” depois de uma falha que permite repetir."""
        self._retry_button.visible = True

    def hide_retry(self) -> None:
        """Ferramenta bloqueada: repetir não faria nada."""
        self._retry_button.visible = False

    def show_local(self, output: Path) -> None:
        """Arquivo gravado no disco: caminho e “Abrir pasta”."""
        self._output = Path(output)
        self.path.value = str(self._output)
        self.path.visible = True
        self._open_button.visible = True

    def show_drive(self, path: str, link: str) -> None:
        """Arquivo(s) no Drive: pasta/nome e “Abrir no Drive” se houver link."""
        self.path.value = path
        self.path.visible = True
        self._drive_link = link
        self._drive_link_button.visible = bool(link)

    def set_drive_mode(self, enabled: bool, available: bool, hint: str | None) -> None:
        """Troca “Salvar em output/” por “Salvar no Drive” (ver ``ResultPanel``)."""
        self._save_drive_button.visible = enabled
        self._save_drive_button.disabled = enabled and not available
        self._save_drive_button.tooltip = hint
        self._save_output_button.visible = not enabled

    def _save(self, _event=None) -> None:
        if self._on_save is not None:
            self._on_save()

    def _save_output(self, _event=None) -> None:
        if self._on_save_output is not None:
            self._on_save_output()

    def _save_drive(self, _event=None) -> None:
        if self._on_save_drive is not None:
            self._on_save_drive()

    def _retry(self, _event=None) -> None:
        if self._on_retry is not None:
            self._on_retry()

    def _open_folder(self, _event=None) -> None:
        if self._output is not None:
            open_folder(self._output)

    def _open_drive_link(self, _event=None) -> None:
        open_url(self._drive_link)
