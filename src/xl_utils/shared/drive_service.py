"""Regra de I/O do Drive: escolher, abrir, autorizar pasta e gravar.

Parte síncrona da sessão do Drive (ADR 0002): roda fora da UI thread, sem
Flet. ``ui/drive.py`` só ocupa a sessão, avisa a tela e chama o serviço.
"""

from __future__ import annotations

import shutil
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from xl_utils.core.io import dump_workbook
from xl_utils.core.paths import free_name
from xl_utils.core.save import SaveError, SaveItem, split_item
from xl_utils.shared import drive_auth, drive_cache, drive_pick, drive_web_pick
from xl_utils.shared.accounts import Account
from xl_utils.shared.drive import (
    DriveApiError,
    DriveClient,
    DriveFile,
    FolderPermissionError,
    static_token,
    token_provider,
)
from xl_utils.shared.drive_store import FolderGrant, FolderStore
from xl_utils.shared.drive_web_pick import PickerConfig


@dataclass(frozen=True, slots=True)
class DriveSaved:
    """Um arquivo que acabou de ser gravado no Drive."""

    name: str
    web_link: str = ""
    folder_id: str = ""
    folder_name: str = ""


class PartialDriveSave(drive_auth.DriveError):
    """Placeholder até a correção do E2-7."""

    def __init__(self, message: str, *, saved=(), total: int = 0) -> None:
        super().__init__(message)
        self.saved = list(saved)
        self.total = total


class FolderPickAborted(Exception):
    """O Cancelar da barra desistiu da pasta; não é recusa (ADR 0018)."""


def _refuse_other_types(files: Sequence[DriveFile], mimetypes: Sequence[str]) -> None:
    """Rede de segurança do filtro do Picker: nada fora do tipo é baixado."""
    for file in files:
        if not file.accepted_by(mimetypes):
            raise DriveApiError(
                f"“{file.name}” não é de um tipo que esta ferramenta lê; "
                "nada foi baixado."
            )


def _fresh_token(account: Account) -> str:
    """Token de acesso da conta, renovado agora, para entregar ao Picker JS."""
    return token_provider(account, drive_auth.load_client())(False)


def _client_for(account: Account) -> DriveClient:
    """Monta o cliente da Drive API com o refresh token da conta."""
    return DriveClient(token_provider(account, drive_auth.load_client()))


def _client_for_pick(token: str) -> DriveClient:
    """Cliente que usa o token curto devolvido pelo próprio Picker."""
    return DriveClient(static_token(token))


@dataclass(slots=True)
class DriveDeps:
    """As dependências trocáveis do Drive (testes e `--web` as substituem)."""

    # `default_factory` resolve o atributo na construção (como `x or módulo.x`),
    # então um `monkeypatch` no módulo continua valendo.
    authorize: Callable[[], Account] = field(
        default_factory=lambda: drive_auth.authorize
    )
    picker: Callable[..., drive_pick.PickedFiles] = field(
        default_factory=lambda: drive_pick.pick_files
    )
    web_picker: Callable[..., drive_pick.PickedFiles] = field(
        default_factory=lambda: drive_web_pick.pick_in_browser
    )
    picker_config: Callable[[], PickerConfig | None] = field(
        default_factory=lambda: drive_web_pick.load_picker_config
    )
    token_for: Callable[[Account], str] = field(default_factory=lambda: _fresh_token)
    client_factory: Callable[[Account], DriveClient] = field(
        default_factory=lambda: _client_for
    )
    client_for_pick: Callable[[str], DriveClient] = field(
        default_factory=lambda: _client_for_pick
    )
    cache_root: Path | None = None


class DriveService:
    """Parte bloqueante do Drive: nada aqui toca a tela."""

    def __init__(self, deps: DriveDeps, folders: FolderStore) -> None:
        self.deps = deps
        self.folders = folders
        self._pick_cancel: threading.Event | None = None

    def open_sync(
        self,
        account: Account,
        multiple: bool,
        mimetypes: Sequence[str],
    ) -> list[Path]:
        """Parte bloqueante de :meth:`open_from_drive`."""
        selection = self.pick(account, multiple=multiple, mimetypes=mimetypes)
        if selection.cancelled:
            return []
        client = (
            self.deps.client_for_pick(selection.access_token)
            if selection.access_token
            else self.deps.client_factory(account)
        )
        # Todos os metadados antes de qualquer download: um item fora do tipo
        # recusa a escolha inteira, sem deixar cópia parcial no cache.
        files = [client.metadata(file_id) for file_id in selection.ids]
        _refuse_other_types(files, mimetypes)
        directory = drive_cache.new_session(self.deps.cache_root)
        try:
            paths: list[Path] = []
            for metadata in files:
                data, name = client.payload(metadata)
                origin = drive_cache.DriveOrigin(
                    file_id=metadata.id,
                    name=name,
                    mime_type=metadata.mime_type,
                    parent=metadata.parents[0] if metadata.parents else "",
                    account=account.email,
                )
                paths.append(drive_cache.store(directory, name, data, origin=origin))
        except Exception:
            shutil.rmtree(directory, ignore_errors=True)
            raise
        return paths

    def pick(
        self,
        account: Account,
        cancel: threading.Event | None = None,
        **options: Any,  # repassados como estão ao Picker de desktop ou ao JS
    ) -> drive_pick.PickedFiles:
        """Escolhe no Picker JS quando há API key; senão, no Picker de desktop.

        O Picker JS usa o token da conta, renovado antes de abrir a página: a
        concessão vale para ele e não há tela de consentimento (ADR 0026). Sem
        a config do Picker, o de desktop pede um consentimento por escolha.
        Roda fora da UI thread; :meth:`cancel_pick` interrompe a espera.
        """
        cancel = cancel or threading.Event()
        self._pick_cancel = cancel
        try:
            config = self.deps.picker_config()
            if config is None:
                return self.deps.picker(
                    login_hint=account.email, cancel=cancel, **options
                )
            token = self.deps.token_for(account)
            return self.deps.web_picker(config, token, cancel=cancel, **options)
        finally:
            self._pick_cancel = None

    def cancel_pick(self) -> None:
        """Desiste da escolha em curso no navegador; vira escolha vazia."""
        cancel = self._pick_cancel
        if cancel is not None:
            cancel.set()

    def authorize_folder_sync(self, account: Account) -> FolderGrant | None:
        cancel = threading.Event()
        selection = self.pick(account, cancel, folders=True)
        if cancel.is_set():
            raise FolderPickAborted
        if selection.cancelled:
            return None
        folder_id = selection.ids[0]
        client = (
            self.deps.client_for_pick(selection.access_token)
            if selection.access_token
            else self.deps.client_factory(account)
        )
        metadata = client.metadata(folder_id)
        if not metadata.is_folder:
            raise DriveApiError("O item escolhido não é uma pasta do Drive.")
        return self.folders.save(account.email, folder_id, metadata.name)

    def save_sync(
        self,
        account: Account,
        items: Sequence[SaveItem],
        folder: FolderGrant | None,
    ) -> list[DriveSaved]:
        client = self.deps.client_factory(account)
        parent = folder.folder_id if folder else None
        if parent:
            try:
                client.metadata(parent)
            except DriveApiError as error:
                if error.status in {403, 404}:
                    raise FolderPermissionError(
                        "Esta conta não vê a pasta de destino. Use a mesma "
                        "conta que abriu a planilha e autorize a pasta no "
                        "seletor do Drive.",
                        status=error.status,
                    ) from error
                raise
        saved: list[DriveSaved] = []
        parts = [part for item in items for part in split_item(item)]
        try:
            self._upload_parts(client, parts, parent, folder, saved)
        except Exception as error:
            if not saved:
                raise
            raise PartialDriveSave(
                f"{len(saved)} de {len(parts)} arquivo(s) gravado(s) antes da "
                f"falha: {error}",
                saved=saved,
                total=len(parts),
            ) from error
        return saved

    def _upload_parts(
        self,
        client: DriveClient,
        parts: Sequence[SaveItem],
        parent: str | None,
        folder: FolderGrant | None,
        saved: list[DriveSaved],
    ) -> None:
        """Grava parte por parte; ``saved`` guarda o que já chegou ao Drive."""
        for item in parts:
            try:
                data = dump_workbook(item.sheets)
            except Exception as error:  # noqa: BLE001 - vira falha de gravação
                raise SaveError(
                    f"Não foi possível preparar {item.suggested_name}: {error}"
                ) from error
            name = free_name(
                Path(item.suggested_name).stem or "Planilha",
                ".xlsx",
                lambda candidate: client.exists(parent, candidate),
            )
            uploaded = client.upload(name, data, parent=parent)
            saved.append(
                DriveSaved(
                    name=uploaded.name or name,
                    web_link=uploaded.web_view_link,
                    folder_id=parent or "",
                    folder_name=folder.name if folder else "Meu Drive",
                )
            )
