"""Gravação no Drive: conta de origem, concessão de pasta e envio."""

from collections.abc import Sequence
from typing import TYPE_CHECKING

import flet as ft

from xl_utils.core.save import SaveError, SaveItem
from xl_utils.shared import drive_auth, drive_cache
from xl_utils.shared.accounts import Account
from xl_utils.shared.drive import FolderPermissionError
from xl_utils.shared.drive_service import (
    DriveSaved,
    FolderPickAborted,
    PartialDriveSave,
)
from xl_utils.shared.drive_store import FolderGrant
from xl_utils.shared.log import RunLog
from xl_utils.ui.drive import DriveSession

if TYPE_CHECKING:
    from xl_utils.ui.components.tool_layout import ToolLayout


class DriveSaveFlow:
    """“Salvar no Drive”: pede a pasta quando preciso e grava na conta de origem."""

    def __init__(self, host: ToolLayout, drive: DriveSession | None) -> None:
        self._host = host
        self._drive = drive

    def cancel_pick(self) -> None:
        """Cancelar da barra durante a escolha de pasta (ADR 0018)."""
        if self._drive is not None:
            self._drive.cancel_pick()

    def _drive_changed(self) -> None:
        """Reavalia o botão do Drive quando contas entram ou saem."""
        self._update_drive_mode()
        self._host._refresh()

    def _update_drive_mode(self) -> None:
        """Mostra “Salvar no Drive” só quando a entrada veio do Drive.

        O botão grava na conta de origem; sem ela, fica desabilitado e o
        tooltip diz por quê.
        """
        has_origin = any(drive_cache.is_cached(path) for path in self._host.state.files)
        account = None
        hint = None
        if has_origin and self._drive is not None:
            origins = drive_cache.origins(self._host.state.files)
            account = self._drive.account_for(origins)
            hint = (
                f"Grava no Drive de {account.email}"
                if account is not None
                else _missing_origin_account(origins)
            )
        self._host.result.set_drive_mode(has_origin, account is not None, hint)

    def _save_drive_clicked(self, _event=None) -> None:
        """Leva o resultado para a pasta do Drive, pedindo a pasta se preciso."""
        items = list(self._host.state.save_items)
        if not items or self._drive is None:
            return
        page = self._host._page()
        if page is None:
            self._host.saver.save_failed(
                SaveError("A janela ainda não está pronta para gravar no Drive.")
            )
            return
        origins = drive_cache.origins(self._host.state.files)
        account = self._drive.account_for(origins)
        if account is None:
            self._host.saver.save_failed(SaveError(_missing_origin_account(origins)))
            return
        folders = drive_cache.parents(self._host.state.files)
        if not folders:
            page.run_task(self._drive_upload, account, items, None, True)
            return
        if len(folders) > 1:
            self._ask_drive_folder(page, account, items, "")
            return
        folder = next(iter(folders))
        grant = self._drive.folder_grant(account, folder)
        if grant is None:
            self._ask_drive_folder(page, account, items, folder)
            return
        page.run_task(self._drive_upload, account, items, grant, False)

    def _ask_drive_folder(
        self,
        page: ft.Page,
        account: Account,
        items: list[SaveItem],
        folder_id: str,
    ) -> None:
        """Explica a concessão de pasta e oferece a raiz como saída."""
        know_folder = bool(folder_id)
        title = (
            "Autorizar a pasta no Drive" if know_folder else "Escolher a pasta no Drive"
        )
        content = (
            "O Google só permite gravar na pasta do arquivo original depois "
            "que você a escolhe uma vez no seletor do Drive. Escolha a pasta "
            "de origem para liberar a gravação."
            if know_folder
            else "As planilhas vieram de pastas diferentes. Escolha uma pasta "
            "de destino no Drive; a escolha fica lembrada para as próximas "
            "gravações."
        )
        content = f"{content} Use a conta {account.email}."

        def to_root(_event=None) -> None:
            page.pop_dialog()
            note = (
                "A pasta de origem não foi autorizada; o resultado foi para a "
                "raiz do Meu Drive."
                if know_folder
                else "A pasta não foi escolhida; o resultado foi para a raiz "
                "do Meu Drive."
            )
            page.run_task(self._drive_upload, account, items, None, True, note)

        def choose(_event=None) -> None:
            page.pop_dialog()
            page.run_task(self._drive_pick_folder, account, items)

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(title),
                content=ft.Text(content),
                actions=[
                    ft.TextButton("Salvar na raiz", on_click=to_root),
                    ft.FilledButton(
                        "Autorizar pasta" if know_folder else "Escolher pasta",
                        on_click=choose,
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
        )

    async def _drive_pick_folder(
        self,
        account: Account,
        items: list[SaveItem],
    ) -> None:
        """Abre o seletor de pasta e tenta gravar de novo com a concessão."""
        if self._drive is None or self._host.busy.reason:
            return
        self._host.result.set_saving("Escolha a pasta no navegador que abriu...")
        self._host.busy.set("pick")
        try:
            grant = await self._drive.authorize_folder(account)
        except FolderPickAborted:
            self._pick_aborted()
            return
        except drive_auth.DriveError as error:
            self._host.saver.save_failed(error)
            return
        except Exception as error:  # falha de autorização
            self._host.saver.save_failed(
                SaveError(f"Falha ao autorizar a pasta: {error}")
            )
            return
        finally:
            self._host.busy.set("")
        if grant is None:
            await self._drive_upload(
                account,
                items,
                None,
                True,
                "A pasta não foi autorizada; o resultado foi para a raiz do Meu Drive.",
            )
            return
        await self._drive_upload(account, items, grant, True)

    def _pick_aborted(self) -> None:
        """Cancelar da barra na escolha de pasta: nada gravado, volta a salvar."""
        log = self._host.state.log or RunLog()
        log.warning("Escolha da pasta no Drive cancelada; nada foi gravado.")
        self._host.result.back_to_ready()
        self._host.busy.record(log, diagnostics=False)
        self._host._refresh()

    async def _drive_upload(
        self,
        account: Account,
        items: list[SaveItem],
        folder: FolderGrant | None,
        retry: bool,
        note: str = "",
    ) -> None:
        """Grava os itens no Drive, fora da UI thread."""
        if self._drive is None or self._host.busy.reason:
            return
        self._host.result.set_saving("Salvando no Drive...")
        self._host.busy.set("save")
        try:
            saved = await self._drive.save_to_drive(account, items, folder)
        except FolderPermissionError as error:
            if retry:
                self._host.saver.save_failed(error)
                return
            if folder is not None:
                self._drive.forget_folder(account, folder.folder_id)
            page = self._host._page()
            if page is None:
                self._host.saver.save_failed(error)
                return
            # Nada está sendo gravado enquanto a pessoa escolhe a pasta.
            self._host.result.back_to_ready()
            self._ask_drive_folder(
                page,
                account,
                items,
                folder.folder_id if folder else "",
            )
            return
        except PartialDriveSave as error:
            self._drive_partial(error)
            return
        except (drive_auth.DriveError, SaveError) as error:
            self._host.saver.save_failed(error)
            return
        except Exception as error:  # falha de gravação
            self._host.saver.save_failed(
                SaveError(f"Falha ao salvar no Drive: {error}")
            )
            return
        finally:
            self._host.busy.set("")
        self._drive_saved(saved, account, note)

    def _drive_partial(self, error: PartialDriveSave) -> None:
        """Gravação parada no meio: diz o que já está no Drive antes do erro."""
        log = self._host.state.log or RunLog()
        for item in error.saved:
            log.success(f"Salvo no Drive: {item.name}")
        self._host.state.log = log
        self._host.saver.save_failed(error)
        names = ", ".join(item.name for item in error.saved)
        self._host.result.set_save_error(
            "Salvo em parte no Drive",
            f"Já no Drive: {names}. {error} Salvar de novo grava todos outra vez.",
        )

    def _drive_saved(
        self,
        saved: Sequence[DriveSaved],
        account: Account,
        note: str = "",
    ) -> None:
        """Atualiza o painel e o log depois de gravar no Drive."""
        if not saved:
            self._host.saver.save_failed(
                SaveError("O Google não confirmou nenhum arquivo gravado.")
            )
            return
        log = self._host.state.log or RunLog()
        for item in saved:
            log.success(f"Salvo no Drive: {item.name}")
        if note:
            log.warning(note)
        self._host.result.set_drive_success(
            saved,
            self._host.state.result or {},
            account.email,
            note,
        )
        self._host.busy.record(log)
        self._host._refresh()


def _missing_origin_account(origins: Sequence[drive_cache.DriveOrigin]) -> str:
    """Explica por que não dá para salvar: a conta que abriu o arquivo saiu."""
    email = next((item.account for item in origins if item.account), "")
    if email:
        return f"Entre de novo com {email} para salvar no Drive."
    return "Abra o arquivo de novo pelo Drive para salvar lá."
