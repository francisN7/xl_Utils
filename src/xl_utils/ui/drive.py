"""Estado do Drive compartilhado pelo menu do topo e pela tela inicial."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence
from pathlib import Path

from xl_utils.core.save import SaveItem
from xl_utils.shared import accounts, drive_auth, drive_cache
from xl_utils.shared.accounts import Account, AccountStore
from xl_utils.shared.drive import SPREADSHEET_MIMES
from xl_utils.shared.drive_service import DriveDeps, DriveSaved, DriveService
from xl_utils.shared.drive_store import FolderGrant, FolderStore
from xl_utils.shared.profiles import Profile, ProfileStore


class DriveSession:
    """Contas, conta ativa e o login em andamento.

    O login roda fora da thread da UI; quem escuta recebe um aviso quando o
    estado muda e só então redesenha os controles.
    """

    def __init__(
        self,
        store: AccountStore | None = None,
        *,
        deps: DriveDeps | None = None,
        configured: bool | None = None,
        folders: FolderStore | None = None,
        profiles: ProfileStore | None = None,
    ) -> None:
        self._store = store or AccountStore()
        self.service = DriveService(
            deps or DriveDeps(), folders or FolderStore(root=self._store.root)
        )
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
            account = await asyncio.to_thread(self.service.deps.authorize)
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
                self.service.open_sync, target, multiple, mimetypes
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

    def cancel_pick(self) -> None:
        """Desiste da escolha em curso no navegador; vira escolha vazia."""
        self.service.cancel_pick()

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
        return self.service.folders.get(account.email, folder_id)

    def forget_folder(self, account: Account, folder_id: str) -> None:
        """Esquece uma concessão que o Google deixou de aceitar."""
        try:
            self.service.folders.forget(account.email, folder_id)
        except drive_auth.DriveError:
            return

    async def authorize_folder(self, account: Account) -> FolderGrant | None:
        """Pede uma pasta no Picker e guarda a concessão por conta.

        Roda fora da UI thread. Recusar no Picker não é erro: devolve ``None``
        para o chamador cair na raiz do Meu Drive. O Cancelar da barra
        (:meth:`cancel_pick`) levanta ``FolderPickAborted`` (``shared.drive_service``)
        e sessão ocupada é ``DriveError``: nos dois casos nada vai para a raiz.
        """
        if self.busy:
            raise drive_auth.DriveError("O Google Drive ainda está ocupado.")
        self._occupy("Escolhendo a pasta no Drive…")
        self.error = None
        self.notify()
        try:
            return await asyncio.to_thread(self.service.authorize_folder_sync, account)
        except (drive_auth.DriveError, accounts.AccountsError) as error:
            self.error = str(error)
            raise
        finally:
            self._release()
            self.notify()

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
                self.service.save_sync,
                account,
                tuple(items),
                folder,
            )
        finally:
            self._release()
            self.notify()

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
