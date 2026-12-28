"""Seletor de arquivo clicável usado por todas as ferramentas."""

import contextlib
from collections.abc import Callable, Sequence
from pathlib import Path

import flet as ft

from xl_utils.core.mime import (
    SUPPORTED_SUFFIXES,
    FormatCheck,
    has_spreadsheet,
    picker_label,
    picker_suffixes,
)
from xl_utils.shared.accounts import Account
from xl_utils.shared.drive import mimes_for
from xl_utils.ui import theme
from xl_utils.ui.components.account_label import display_name
from xl_utils.ui.drive import DriveSession

DRIVE_BUTTON_SIZE = 44
DRIVE_SPACING = 10


def _dropzone_label(multiple: bool, sheets: bool) -> str:
    """Chamada da dropzone: sem planilha aceita, o certo é "arquivo"."""
    if sheets:
        return "Clique para selecionar " + (
            "as planilhas" if multiple else "a planilha"
        )
    return "Clique para selecionar " + ("os arquivos" if multiple else "o arquivo")


def _change_label(multiple: bool, sheets: bool) -> str:
    """Chamada da dropzone já com arquivo: trocar ou acrescentar."""
    if multiple:
        return "Adicionar outro arquivo"
    return "Trocar a planilha" if sheets else "Trocar o arquivo"


def _picker_title(sheets: bool) -> str:
    """Título do seletor nativo: sem planilha aceita, pede PDF ou imagem."""
    return "Selecione a planilha" if sheets else "Selecione o PDF ou a imagem"


class FileInput:
    """Área no estilo dropzone que abre o seletor nativo ao clique."""

    def __init__(
        self,
        on_change: Callable[[list[Path]], None],
        *,
        multiple: bool = False,
        drive: DriveSession | None = None,
        accepted: frozenset[str] = SUPPORTED_SUFFIXES,
    ) -> None:
        self._on_change = on_change
        self._multiple = multiple
        self._extensions = [suffix.lstrip(".") for suffix in picker_suffixes(accepted)]
        self._mimetypes = mimes_for(accepted)
        sheets = has_spreadsheet(accepted)
        self._empty_label = _dropzone_label(multiple, sheets)
        self._change_label = _change_label(multiple, sheets)
        self._picker_title = _picker_title(sheets)
        self._drive = drive
        self._files: list[Path] = []
        self._formats: dict[Path, FormatCheck] = {}
        self._busy = False
        self._drive_waiting = False
        self._picker = ft.FilePicker()
        self._picker_attached = False

        self._dropzone_text = ft.Text(
            self._empty_label,
            size=theme.FONT_SM,
            weight=ft.FontWeight.BOLD,
        )
        self._file_rows = ft.Column(spacing=6)
        self._hint = ft.Text(
            "Nenhum arquivo selecionado.",
            size=theme.FONT_XS,
            color=theme.palette.MUTED,
        )

        self._dropzone = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Icon(ft.Icons.UPLOAD_FILE, size=26, color=theme.palette.PURPLE),
                    self._dropzone_text,
                    ft.Text(
                        f"seletor nativo · {picker_label(accepted)}",
                        size=theme.FONT_XS,
                        color=theme.palette.MUTED,
                    ),
                ],
                spacing=4,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            on_click=self._open_picker,
            border=ft.Border.all(1, theme.palette.BORDER),
            border_radius=12,
            padding=22,
            bgcolor=theme.palette.BACKGROUND_DEEP,
            ink=True,
            expand=True,
        )

        self._drive_button = ft.Container(
            content=_drive_icon(),
            width=DRIVE_BUTTON_SIZE,
            height=DRIVE_BUTTON_SIZE,
            border=ft.Border.all(1, theme.palette.BORDER),
            border_radius=12,
            bgcolor=theme.palette.BACKGROUND_DEEP,
            alignment=ft.Alignment.CENTER,
            ink=True,
            tooltip=_drive_tooltip(drive),
            on_click=self._open_drive,
            visible=bool(drive and drive.accounts),
        )

        self._entry_row = ft.Row(
            controls=[self._dropzone, self._drive_button],
            spacing=DRIVE_SPACING,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

        self.control = ft.Column(
            controls=[self._entry_row, self._file_rows, self._hint],
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        if drive is not None:
            drive.subscribe(self._drive_changed)

    def _open_picker(self, _event=None) -> None:
        try:
            page = self.control.page
        except RuntimeError:
            return
        if not self._picker_attached:
            page.services.append(self._picker)
            self._picker_attached = True
        page.run_task(self._pick)

    async def _pick(self) -> None:
        files = await self._picker.pick_files(
            dialog_title=self._picker_title,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=self._extensions,
            allow_multiple=self._multiple,
        )
        paths = [Path(file.path) for file in files if file.path]
        if paths:
            self.set_files(paths)

    def _page(self) -> ft.Page | None:
        try:
            page = self.control.page
        except RuntimeError:
            return None
        if page is None or not hasattr(page, "run_task"):
            return None
        return page

    def _open_drive(self, _event=None) -> None:
        """Abre o seletor do Drive direto na conta selecionada no painel."""
        page = self._page()
        if page is None or self._drive is None or self._busy:
            return
        account = self._drive.active_account
        if account is None:
            return
        page.run_task(self._drive_open, account)

    async def _drive_open(self, account: Account) -> None:
        """Baixa as planilhas escolhidas e entrega ao mesmo fluxo do local."""
        if self._drive is None:
            return
        self._set_drive_waiting(True)
        try:
            paths = await self._drive.open_from_drive(
                account,
                multiple=self._multiple,
                mimetypes=self._mimetypes,
            )
        finally:
            self._set_drive_waiting(False)
        if paths:
            self.set_files(paths)
        elif self._drive.error:
            self._show_error(self._drive.error)

    def _set_drive_waiting(self, waiting: bool) -> None:
        """Enquanto a escolha está no navegador, o botão do Drive vira Cancelar.

        O Picker não avisa o app quando o Google recusa o token ou a aba fica
        aberta esquecida; o botão dá a saída sem esperar o tempo-limite.
        """
        self._drive_waiting = waiting
        if waiting:
            self._drive_button.content = ft.Icon(
                ft.Icons.CLOSE, size=22, color=theme.palette.RED
            )
            self._drive_button.tooltip = "Cancelar a escolha no Google Drive"
            self._drive_button.on_click = self._cancel_drive
            self._drive_button.disabled = False
            self._hint.value = "Escolha no navegador que abriu, ou cancele no ×."
            self._hint.color = theme.palette.MUTED
            self._refresh()
            return
        self._drive_button.content = _drive_icon()
        self._drive_button.tooltip = _drive_tooltip(self._drive)
        self._drive_button.on_click = self._open_drive
        self._drive_button.disabled = self._busy
        self._render()

    def _cancel_drive(self, _event=None) -> None:
        if self._drive is not None:
            self._drive.cancel_pick()

    def _drive_changed(self) -> None:
        """Reaparece ou some o botão quando contas entram ou saem."""
        if self._drive is None or self._drive_waiting:
            return
        self._drive_button.visible = bool(self._drive.accounts)
        self._drive_button.disabled = self._busy or self._drive.busy
        self._drive_button.tooltip = _drive_tooltip(self._drive)
        self._render_drive()

    def _render_drive(self) -> None:
        with contextlib.suppress(RuntimeError):
            self._drive_button.update()

    def _show_error(self, message: str) -> None:
        self._hint.value = message
        self._hint.color = theme.palette.ERROR_TEXT
        self._refresh()

    def set_files(self, paths: list[Path]) -> None:
        if self._multiple:
            for path in paths:
                if path not in self._files:
                    self._files.append(path)
        else:
            self._files = list(paths[:1])
        self._render()
        self._on_change(list(self._files))

    def set_formats(self, checks: Sequence[FormatCheck]) -> None:
        """Guarda a checagem de formato de cada arquivo e atualiza a lista."""
        self._formats = {check.path: check for check in checks}
        self._render()

    def set_busy(self, busy: bool) -> None:
        """Bloqueia a troca de arquivos enquanto uma execução está em andamento."""
        self._busy = busy
        if not self._drive_waiting:
            self._drive_button.disabled = busy or bool(
                self._drive is not None and self._drive.busy
            )
        self._render()

    def _remove(self, path: Path) -> None:
        self._files = [item for item in self._files if item != path]
        self._render()
        self._on_change(list(self._files))

    def _render(self) -> None:
        self._file_rows.controls = [self._file_row(path) for path in self._files]
        self._hint.color = theme.palette.MUTED
        if self._files:
            self._hint.value = f"{len(self._files)} arquivo(s) selecionado(s)."
            self._dropzone_text.value = self._change_label
        else:
            self._hint.value = "Nenhum arquivo selecionado."
            self._dropzone_text.value = self._empty_label
        self._dropzone.disabled = self._busy
        self._refresh()

    def _file_row(self, path: Path) -> ft.Control:
        try:
            size = path.stat().st_size
        except OSError:
            size = 0

        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Container(
                        content=ft.Text(
                            path.suffix.upper().lstrip(".") or "FILE",
                            size=theme.FONT_XS,
                            weight=ft.FontWeight.BOLD,
                            color=theme.palette.GREEN,
                        ),
                        bgcolor=theme.palette.SUCCESS_BG,
                        border_radius=5,
                        padding=6,
                    ),
                    ft.Column(
                        controls=self._file_details(path, size),
                        spacing=0,
                        expand=True,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        icon_size=16,
                        tooltip="Remover",
                        disabled=self._busy,
                        on_click=lambda _event, item=path: self._remove(item),
                    ),
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=theme.palette.BACKGROUND_DEEP,
            border=ft.Border.all(1, theme.palette.BORDER),
            border_radius=8,
            padding=9,
        )

    def _file_details(self, path: Path, size: int) -> list[ft.Control]:
        details: list[ft.Control] = [
            ft.Text(
                path.name,
                size=theme.FONT_SM,
                max_lines=2,
                overflow=ft.TextOverflow.ELLIPSIS,
                tooltip=path.name,
            ),
            ft.Text(
                _format_size(size),
                size=theme.FONT_XS,
                color=theme.palette.MUTED,
            ),
        ]
        check = self._formats.get(path)
        if check is not None and not check.identified:
            details.append(
                ft.Text(
                    f"Não foi possível identificar o formato ({check.reason})",
                    size=theme.FONT_XS,
                    color=theme.palette.ERROR_TEXT,
                )
            )
        elif check is not None and check.diverges:
            details.append(
                ft.Text(
                    check.reason,
                    size=theme.FONT_XS,
                    color=theme.palette.ORANGE,
                )
            )
        return details

    def _refresh(self) -> None:
        with contextlib.suppress(RuntimeError):
            self.control.update()


def _drive_icon() -> ft.Icon:
    return ft.Icon(ft.Icons.ADD_TO_DRIVE, size=22, color=theme.palette.PURPLE)


def _drive_tooltip(drive: DriveSession | None) -> str:
    """Diz em qual conta o “Abrir do Drive” vai abrir."""
    account = drive.active_account if drive is not None else None
    if account is None:
        return "Abrir do Drive"
    nickname = drive.profile_for(account.email).nickname if drive else ""
    return f"Abrir do Drive — {display_name(account, nickname=nickname)}"


def _format_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"
