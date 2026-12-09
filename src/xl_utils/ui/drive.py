"""Estado do Drive compartilhado pelo menu do topo e pela tela inicial."""

from __future__ import annotations

import asyncio
import shutil
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from xl_utils.core.io import dump_workbook
from xl_utils.core.paths import free_name
from xl_utils.core.save import SaveError, SaveItem, split_item
from xl_utils.shared import (
    accounts,
    drive_auth,
    drive_cache,
    drive_pick,
    drive_web_pick,
)
from xl_utils.shared.accounts import Account, AccountStore
from xl_utils.shared.drive import (
    SPREADSHEET_MIMES,
    DriveApiError,
    DriveClient,
    DriveFile,
    FolderPermissionError,
    static_token,
    token_provider,
)
from xl_utils.shared.drive_store import FolderGrant, FolderStore
from xl_utils.shared.drive_web_pick import PickerConfig
from xl_utils.shared.profiles import Profile, ProfileStore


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


class DriveSession:
    """Contas, conta ativa e o login em andamento.

    O login roda fora da thread da UI; quem escuta recebe um aviso quando o
    estado muda e só então redesenha os controles.
    """

    def __init__(
        self,
        store: AccountStore | None = None,
        authorize: Callable[[], Account] | None = None,
        *,
        configured: bool | None = None,
        picker: Callable[..., drive_pick.PickedFiles] | None = None,
        web_picker: Callable[..., drive_pick.PickedFiles] | None = None,
        picker_config: Callable[[], PickerConfig | None] | None = None,
        token_for: Callable[[Account], str] | None = None,
        client_factory: Callable[[Account], DriveClient] | None = None,
        cache_root: Path | None = None,
        folders: FolderStore | None = None,
        profiles: ProfileStore | None = None,
    ) -> None:
        self._store = store or AccountStore()
        self._authorize = authorize or drive_auth.authorize
        self._picker = picker or drive_pick.pick_files
        self._web_picker = web_picker or drive_web_pick.pick_in_browser
        self._picker_config = picker_config or drive_web_pick.load_picker_config
        self._token_for = token_for or _fresh_token
        self._pick_cancel: threading.Event | None = None
        self._client_factory = client_factory or _client_for
        self._cache_root = cache_root
        self._folders = folders or FolderStore(root=self._store.root)
        self._profiles = profiles or ProfileStore(root=self._store.root)
        self._listeners: list[Callable[[], None]] = []
        self.accounts: list[Account] = []
        self.profiles: dict[str, Profile] = {}
        self.active: str | None = None
        self.busy = False
        self.busy_reason = ""
        self.error: str | None = None
        self.configured = (
            drive_auth.is_configured() if configured is None else configured
        )
        self.reload()

    @property
    def active_account(self) -> Account | None:
        """Devolve o registro da conta selecionada, se houver."""
        for account in self.accounts:
            if account.email == self.active:
                return account
        return None

    def profile_for(self, email: str) -> Profile:
        """Apelido e foto da conta; sem perfil gravado, um vazio."""
        return self.profiles.get(email) or Profile()

    def subscribe(self, listener: Callable[[], None]) -> None:
        """Registra um redesenho para quando o estado mudar."""
        self._listeners.append(listener)

    def reload(self) -> None:
        """Relê as contas, os perfis e a selecionada; sem marca, vale a primeira.

        Chaveiro trancado: nenhuma conta aparece, a mensagem vai para ``error``
        e nada é apagado; destrancado, o próximo ``reload`` as traz de volta.
        """
        try:
            self.accounts = self._store.list()
        except accounts.VaultError as error:
            self.accounts = []
            self.error = str(error)
        emails = [account.email for account in self.accounts]
        self.profiles = {email: self._profiles.get(email) for email in emails}
        active = self._store.active()
        self.active = active if active in emails else (emails[0] if emails else None)

    def _occupy(self, reason: str) -> None:
        """Marca a sessão ocupada e diz por quê (o topo mostra o motivo)."""
        self.busy = True
        self.busy_reason = reason

    def _release(self) -> None:
        self.busy = False
        self.busy_reason = ""

    def notify(self) -> None:
        """Avisa todos os controles inscritos."""
        for listener in self._listeners:
            listener()

    async def connect(self) -> None:
        """Abre o navegador e guarda a conta autorizada, fora da UI thread."""
        if self.busy:
            return
        if not self.configured:
            self.error = "Configure o cliente OAuth do Drive antes de entrar."
            self.notify()
            return
        self._occupy("Conectando ao Google…")
        self.error = None
        self.notify()
        try:
            account = await asyncio.to_thread(self._authorize)
            self._store.save(account)
            self._store.set_active(account.email)
        except (drive_auth.DriveError, accounts.AccountsError) as error:
            self.error = str(error)
        except Exception:  # noqa: BLE001 - nunca vazar token ou traceback
            self.error = "Falha inesperada ao entrar no Google Drive."
        finally:
            self._release()
            self.reload()
            self.notify()

    async def open_from_drive(
        self,
        account: Account | None = None,
        *,
        multiple: bool = False,
        mimetypes: Sequence[str] = SPREADSHEET_MIMES,
    ) -> list[Path]:
        """Escolhe planilhas no Drive e devolve cópias locais temporárias.

        ``mimetypes`` é o que a ferramenta lê: o Picker só mostra esses tipos
        (e as pastas), e o que vier fora deles é recusado antes de baixar. O
        Picker, o download e a gravação no cache rodam fora da UI thread. Um
        cancelamento não é erro: devolve lista vazia e nenhuma mensagem.
        """
        if self.busy:
            return []
        target = account or self.active_account
        if target is None:
            self.error = "Entre no Google Drive para abrir uma planilha de lá."
            self.notify()
            return []
        self._occupy("Abrindo do Drive…")
        self.error = None
        self.notify()
        try:
            paths = await asyncio.to_thread(
                self._open_sync, target, multiple, mimetypes
            )
        except (drive_auth.DriveError, accounts.AccountsError) as error:
            self.error = str(error)
            paths = []
        except Exception:  # noqa: BLE001 - nunca vazar token ou traceback
            self.error = "Falha inesperada ao abrir do Google Drive."
            paths = []
        finally:
            self._release()
            self.notify()
        return paths

    def _open_sync(
        self,
        account: Account,
        multiple: bool,
        mimetypes: Sequence[str],
    ) -> list[Path]:
        """Parte bloqueante de :meth:`open_from_drive`."""
        selection = self._pick(account, multiple=multiple, mimetypes=mimetypes)
        if selection.cancelled:
            return []
        client = (
            self._client_for_pick(selection.access_token)
            if selection.access_token
            else self._client_factory(account)
        )
        # Todos os metadados antes de qualquer download: um item fora do tipo
        # recusa a escolha inteira, sem deixar cópia parcial no cache.
        files = [client.metadata(file_id) for file_id in selection.ids]
        _refuse_other_types(files, mimetypes)
        directory = drive_cache.new_session(self._cache_root)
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

    def _pick(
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
            config = self._picker_config()
            if config is None:
                return self._picker(login_hint=account.email, cancel=cancel, **options)
            token = self._token_for(account)
            return self._web_picker(config, token, cancel=cancel, **options)
        finally:
            self._pick_cancel = None

    def cancel_pick(self) -> None:
        """Desiste da escolha em curso no navegador; vira escolha vazia."""
        cancel = self._pick_cancel
        if cancel is not None:
            cancel.set()

    def _client_for_pick(self, token: str) -> DriveClient:
        """Cliente que usa o token curto devolvido pelo próprio Picker."""
        return DriveClient(static_token(token))

    def account_for(
        self,
        origins: Sequence[drive_cache.DriveOrigin],
    ) -> Account | None:
        """Devolve a conta que abriu as planilhas; nunca troca por outra.

        Se ela saiu do app (ou a cópia não guardou o e-mail), devolve ``None``:
        a pasta de origem só é visível para a conta que a abriu (``drive.file``).
        """
        wanted = {item.account for item in origins if item.account}
        for account in self.accounts:
            if account.email in wanted:
                return account
        return None

    def folder_grant(self, account: Account, folder_id: str) -> FolderGrant | None:
        """Devolve a concessão já guardada para a pasta, se existir."""
        return self._folders.get(account.email, folder_id)

    def forget_folder(self, account: Account, folder_id: str) -> None:
        """Esquece uma concessão que o Google deixou de aceitar."""
        try:
            self._folders.forget(account.email, folder_id)
        except drive_auth.DriveError:
            return

    async def authorize_folder(self, account: Account) -> FolderGrant | None:
        """Pede uma pasta no Picker e guarda a concessão por conta.

        Roda fora da UI thread. Recusar no Picker não é erro: devolve ``None``
        para o chamador cair na raiz do Meu Drive. O Cancelar da barra
        (:meth:`cancel_pick`) levanta :class:`FolderPickAborted` e sessão
        ocupada é ``DriveError``: nos dois casos nada vai para a raiz.
        """
        if self.busy:
            raise drive_auth.DriveError("O Google Drive ainda está ocupado.")
        self._occupy("Escolhendo a pasta no Drive…")
        self.error = None
        self.notify()
        try:
            return await asyncio.to_thread(self._authorize_folder_sync, account)
        except (drive_auth.DriveError, accounts.AccountsError) as error:
            self.error = str(error)
            raise
        finally:
            self._release()
            self.notify()

    def _authorize_folder_sync(self, account: Account) -> FolderGrant | None:
        cancel = threading.Event()
        selection = self._pick(account, cancel, folders=True)
        if cancel.is_set():
            raise FolderPickAborted
        if selection.cancelled:
            return None
        folder_id = selection.ids[0]
        client = (
            self._client_for_pick(selection.access_token)
            if selection.access_token
            else self._client_factory(account)
        )
        metadata = client.metadata(folder_id)
        if not metadata.is_folder:
            raise DriveApiError("O item escolhido não é uma pasta do Drive.")
        return self._folders.save(account.email, folder_id, metadata.name)

    async def save_to_drive(
        self,
        account: Account,
        items: Sequence[SaveItem],
        folder: FolderGrant | None = None,
    ) -> list[DriveSaved]:
        """Grava os resultados em ``.xlsx`` na pasta informada, fora da UI thread.

        Cada item recebe um nome livre: ``Nome.xlsx``, ``Nome_001.xlsx``...
        Nada é sobrescrito. Sem ``folder``, o destino é a raiz do Meu Drive.
        """
        if self.busy:
            raise drive_auth.DriveError("O Google Drive ainda está ocupado.")
        if not items:
            return []
        self._occupy("Salvando no Drive…")
        self.error = None
        self.notify()
        try:
            return await asyncio.to_thread(
                self._save_sync,
                account,
                tuple(items),
                folder,
            )
        finally:
            self._release()
            self.notify()

    def _save_sync(
        self,
        account: Account,
        items: Sequence[SaveItem],
        folder: FolderGrant | None,
    ) -> list[DriveSaved]:
        client = self._client_factory(account)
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

    def import_client(self, path: Path) -> None:
        """Importa o JSON do cliente OAuth escolhido pelo usuário."""
        try:
            drive_auth.import_client(path)
        except (drive_auth.DriveError, OSError) as error:
            self.error = str(error)
        else:
            self.configured = True
            self.error = None
        self.notify()

    def save_profile(self, email: str, nickname: str, photo: bytes | None) -> None:
        """Grava apelido e foto da conta e redesenha quem escuta."""
        try:
            self._profiles.save(email, nickname, photo)
            self.error = None
        except OSError:
            # Sem o caminho na mensagem: ele leva o hash da conta, não ajuda.
            self.error = "Não foi possível gravar o perfil da conta."
        self.reload()
        self.notify()

    def switch(self, email: str) -> None:
        """Seleciona outra conta sem apagar nenhuma."""
        try:
            self._store.set_active(email)
            self.error = None
        except accounts.AccountsError as error:
            self.error = str(error)
        self.reload()
        self.notify()

    def logout(self) -> None:
        """Remove só a conta selecionada e seleciona a primeira que sobrar.

        Apelido e foto da conta saem junto. As demais contas e as cópias já
        abertas do Drive continuam intactas.
        """
        if self.active is None or self.busy:
            return
        email = self.active
        self.error = None
        try:
            self._store.remove(email)
        except accounts.AccountsError as error:
            self.error = str(error)
        try:
            self._profiles.remove(email)
        except OSError:
            self.error = self.error or "Não foi possível apagar o perfil da conta."
        remaining = self._store.list()
        if remaining:
            self._store.set_active(remaining[0].email)
        else:
            self._store.clear_active()
        self.reload()
        self.notify()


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
