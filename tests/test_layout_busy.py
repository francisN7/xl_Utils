"""Estado “ocupado” único do ToolLayout: executando, salvando, escolhendo pasta."""

from __future__ import annotations

import asyncio
import threading
from pathlib import Path

import pandas as pd
import pytest

from xl_utils.core.save import SaveItem
from xl_utils.shared import accounts, drive_auth, drive_pick
from xl_utils.shared.drive_service import DriveDeps, DriveSaved, FolderPickAborted
from xl_utils.shared.drive_store import FolderGrant, FolderStore
from xl_utils.shared.profiles import Profile
from xl_utils.ui.components.tool_layout import ToolLayout
from xl_utils.ui.drive import DriveSession

NOME = "saida.xlsx"


def _item(output_dir: Path | None = None) -> SaveItem:
    return SaveItem(
        suggested_name=NOME,
        sheets={"Dados": pd.DataFrame({"nome": ["Ana"]})},
        output_dir=output_dir,
    )


def _account() -> accounts.Account:
    return accounts.Account(email="ana@example.com", refresh_token="token")


class _Page:
    def __init__(self) -> None:
        self.tasks: list[tuple[object, tuple[object, ...]]] = []

    def run_task(self, handler: object, *args: object) -> None:
        self.tasks.append((handler, args))

    def show_dialog(self, _dialog: object) -> None: ...

    def pop_dialog(self) -> None: ...


class _Drive:
    """Sessão falsa; ``on_authorize`` roda dentro da espera da pasta."""

    def __init__(self, on_authorize=None, error: BaseException | None = None):
        self.accounts = [_account()]
        self.active = self.accounts[0].email
        self.busy = False
        self.error: str | None = None
        self.on_authorize = on_authorize
        self.authorize_error = error
        self.uploads: list[FolderGrant | None] = []

    @property
    def active_account(self) -> accounts.Account:
        return self.accounts[0]

    def profile_for(self, _email: str) -> Profile:
        return Profile()

    def subscribe(self, _listener: object) -> None: ...

    def account_for(self, _origins: object) -> accounts.Account:
        return self.accounts[0]

    def folder_grant(self, *_args: object) -> None:
        return None

    async def authorize_folder(self, _account: accounts.Account):
        if self.on_authorize is not None:
            self.on_authorize()
        if self.authorize_error is not None:
            raise self.authorize_error
        return None

    async def save_to_drive(self, _account, items, folder):
        self.uploads.append(folder)
        return [
            DriveSaved(name=item.suggested_name, web_link="", folder_name="Meu Drive")
            for item in items
        ]

    def cancel_pick(self) -> None: ...


def _ready_layout(
    xlsx_file: Path,
    drive: _Drive | None = None,
) -> tuple[ToolLayout, _Page]:
    layout = ToolLayout(
        "Ocupado",
        "Teste",
        run_handler=lambda *_args: None,
        drive=drive,  # type: ignore[arg-type]
    )
    page = _Page()
    layout._page = lambda: page  # type: ignore[method-assign]
    layout.state.select_files([xlsx_file])
    layout.state.save_items = [_item(xlsx_file.parent / "output")]
    layout.result.set_ready({}, "Pronto para salvar", "1 aba")
    return layout, page


def test_run_is_blocked_while_the_folder_is_chosen(xlsx_file: Path) -> None:
    """D2: durante a escolha de pasta, Executar some e não dispara."""
    seen: dict[str, object] = {}
    layout: ToolLayout

    def during() -> None:
        seen["run_visible"] = layout._run_button.visible
        seen["cancel_visible"] = layout._cancel_button.visible
        layout.runner._run()
        seen["tasks"] = len(page.tasks)

    drive = _Drive(on_authorize=during)
    layout, page = _ready_layout(xlsx_file, drive)

    asyncio.run(layout.drive_flow._drive_pick_folder(drive.accounts[0], [_item()]))

    assert seen == {"run_visible": False, "cancel_visible": True, "tasks": 0}
    assert layout._run_button.visible
    assert not layout._cancel_button.visible


def test_bar_cancel_returns_to_ready_without_saving(xlsx_file: Path) -> None:
    """D1: o Cancelar da barra não grava na raiz; volta a pronto para salvar."""
    drive = _Drive(error=FolderPickAborted())
    layout, _ = _ready_layout(xlsx_file, drive)

    asyncio.run(layout.drive_flow._drive_pick_folder(drive.accounts[0], [_item()]))

    assert drive.uploads == []
    assert layout.result.kind == "ready"
    assert layout.result.status == "Pronto para salvar"
    assert layout.result.actions.save_row.visible


def test_busy_drive_warns_instead_of_saving_to_root(xlsx_file: Path) -> None:
    """D1: sessão ocupada avisa; não cai na raiz do Meu Drive."""
    drive = _Drive(error=drive_auth.DriveError("O Google Drive ainda está ocupado."))
    layout, _ = _ready_layout(xlsx_file, drive)

    asyncio.run(layout.drive_flow._drive_pick_folder(drive.accounts[0], [_item()]))

    assert drive.uploads == []
    assert layout.result.status == "Não foi possível salvar"
    assert "ocupado" in layout.result.detail


def test_refusal_in_the_picker_still_goes_to_root(xlsx_file: Path) -> None:
    """ADR 0018: recusar a pasta no Picker grava na raiz, com nota."""
    drive = _Drive()
    layout, _ = _ready_layout(xlsx_file, drive)

    asyncio.run(layout.drive_flow._drive_pick_folder(drive.accounts[0], [_item()]))

    assert drive.uploads == [None]
    assert layout.result.kind == "success"


def test_run_is_blocked_while_saving_to_output(xlsx_file: Path) -> None:
    """D3: gravar em output/ bloqueia Executar e a troca de arquivo."""
    layout, page = _ready_layout(xlsx_file)
    seen: dict[str, object] = {}

    def work() -> list[Path]:
        seen["run_disabled"] = layout._run_button.disabled
        seen["input_busy"] = layout.file_input._busy
        layout.runner._run()
        seen["tasks"] = len(page.tasks)
        return [xlsx_file]

    asyncio.run(layout.saver._write(work, "em output/"))

    assert seen == {"run_disabled": True, "input_busy": True, "tasks": 0}
    assert layout.result.status == "Salvo com sucesso"
    assert not layout._run_button.disabled
    assert not layout.file_input._busy


def _session(tmp_path: Path, picker) -> DriveSession:
    store = accounts.AccountStore(
        tmp_path / "drive",
        protector=lambda data: data,
        unprotector=lambda data: data,
    )
    return DriveSession(
        store=store,
        deps=DriveDeps(
            picker=picker,
            picker_config=lambda: None,
        ),
        configured=True,
        folders=FolderStore(tmp_path / "drive"),
    )


def test_session_busy_is_an_error_not_a_refusal(tmp_path: Path) -> None:
    session = _session(tmp_path, lambda **_kw: drive_pick.PickedFiles())
    session.busy = True

    with pytest.raises(drive_auth.DriveError, match="ocupado"):
        asyncio.run(session.authorize_folder(_account()))


def test_session_bar_cancel_is_not_a_refusal(tmp_path: Path) -> None:
    started = threading.Event()

    def picker(*, cancel: threading.Event, **_kw: object) -> drive_pick.PickedFiles:
        started.set()
        cancel.wait(5)
        return drive_pick.PickedFiles()

    session = _session(tmp_path, picker)

    async def scenario() -> None:
        task = asyncio.create_task(session.authorize_folder(_account()))
        await asyncio.to_thread(started.wait, 5)
        session.cancel_pick()
        await task

    with pytest.raises(FolderPickAborted):
        asyncio.run(scenario())


def test_session_refusal_in_the_picker_returns_none(tmp_path: Path) -> None:
    session = _session(tmp_path, lambda **_kw: drive_pick.PickedFiles())

    assert asyncio.run(session.authorize_folder(_account())) is None
