import asyncio
import json
import threading
from types import SimpleNamespace

import flet as ft
import pytest

from xl_utils.shared import accounts, drive_auth, drive_cache, drive_pick
from xl_utils.shared.drive import (
    PDF_MIME,
    SPREADSHEET_MIMES,
    DriveApiError,
    DriveFile,
)
from xl_utils.shared.drive_service import DriveDeps
from xl_utils.shared.drive_web_pick import PickerConfig
from xl_utils.ui.components.top_menu import TopMenu
from xl_utils.ui.drive import DriveSession


def _protect(data: bytes) -> bytes:
    return b"fake:" + data[::-1]


def _unprotect(blob: bytes) -> bytes:
    return blob[5:][::-1]


@pytest.fixture
def store(tmp_path) -> accounts.AccountStore:
    return accounts.AccountStore(
        tmp_path,
        protector=_protect,
        unprotector=_unprotect,
    )


def _account(email: str) -> accounts.Account:
    return accounts.Account(
        email=email,
        name=email.split("@")[0].title(),
        refresh_token=f"refresh-{email}",
        scopes=("openid", "email"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id="client-id",
    )


def _session(store: accounts.AccountStore, email: str) -> DriveSession:
    return DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: _account(email),
        ),
        configured=True,
    )


def test_connect_saves_and_activates_the_account(
    store: accounts.AccountStore,
) -> None:
    session = _session(store, "ana@example.com")

    asyncio.run(session.connect())

    assert session.active == "ana@example.com"
    assert [account.email for account in session.accounts] == ["ana@example.com"]
    assert session.error is None
    assert session.busy is False


def test_second_login_keeps_both_accounts(store: accounts.AccountStore) -> None:
    asyncio.run(_session(store, "ana@example.com").connect())

    session = _session(store, "zeca@example.com")
    asyncio.run(session.connect())

    assert [account.email for account in session.accounts] == [
        "ana@example.com",
        "zeca@example.com",
    ]
    assert session.active == "zeca@example.com"


def test_switch_changes_the_active_account(store: accounts.AccountStore) -> None:
    asyncio.run(_session(store, "ana@example.com").connect())
    session = _session(store, "zeca@example.com")
    asyncio.run(session.connect())

    session.switch("ana@example.com")

    assert session.active == "ana@example.com"
    assert len(session.accounts) == 2


def test_logout_removes_only_the_selected_and_selects_the_first_left(
    store: accounts.AccountStore,
) -> None:
    for email in ("bia@example.com", "ana@example.com"):
        asyncio.run(_session(store, email).connect())
    session = _session(store, "zeca@example.com")
    asyncio.run(session.connect())

    session.logout()

    assert session.active == "ana@example.com"
    assert store.active() == "ana@example.com"
    assert [account.email for account in session.accounts] == [
        "ana@example.com",
        "bia@example.com",
    ]


def test_last_logout_leaves_no_selection(store: accounts.AccountStore) -> None:
    session = _session(store, "ana@example.com")
    asyncio.run(session.connect())

    session.logout()

    assert session.active is None
    assert session.active_account is None
    assert store.active() is None
    assert session.accounts == []


def test_logout_reports_a_keyring_failure_and_keeps_going(
    store: accounts.AccountStore,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asyncio.run(_session(store, "ana@example.com").connect())
    session = _session(store, "zeca@example.com")
    asyncio.run(session.connect())
    original = store.remove

    def remove(email: str) -> None:
        original(email)
        raise accounts.AccountsError("Chaveiro trancado.")

    monkeypatch.setattr(store, "remove", remove)

    session.logout()

    assert session.error == "Chaveiro trancado."
    assert session.active == "ana@example.com"
    assert [account.email for account in session.accounts] == ["ana@example.com"]


def test_logout_waits_while_busy(store: accounts.AccountStore) -> None:
    session = _session(store, "ana@example.com")
    asyncio.run(session.connect())
    session.busy = True

    session.logout()

    assert session.active == "ana@example.com"
    assert len(session.accounts) == 1


def test_reload_selects_the_first_account_when_the_mark_is_orphan(
    store: accounts.AccountStore,
) -> None:
    for email in ("zeca@example.com", "ana@example.com"):
        asyncio.run(_session(store, email).connect())
    store.active_path.write_text('{"email": "sumiu@example.com"}', encoding="utf-8")

    session = DriveSession(store=store, configured=True)

    assert session.active == "ana@example.com"
    assert session.active_account is not None


def _origin(account: str) -> drive_cache.DriveOrigin:
    return drive_cache.DriveOrigin(
        file_id="id",
        name="planilha.xlsx",
        parent="pasta",
        account=account,
    )


def test_account_for_returns_the_origin_even_with_another_selected(
    store: accounts.AccountStore,
) -> None:
    asyncio.run(_session(store, "ana@example.com").connect())
    session = _session(store, "zeca@example.com")
    asyncio.run(session.connect())

    account = session.account_for([_origin("ana@example.com")])

    assert session.active == "zeca@example.com"
    assert account is not None
    assert account.email == "ana@example.com"


def test_account_for_never_falls_back_to_the_selected(
    store: accounts.AccountStore,
) -> None:
    session = _session(store, "zeca@example.com")
    asyncio.run(session.connect())

    assert session.account_for([_origin("ana@example.com")]) is None
    assert session.account_for([_origin("")]) is None


def test_failure_keeps_the_previous_accounts(store: accounts.AccountStore) -> None:
    asyncio.run(_session(store, "ana@example.com").connect())
    failing = DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: (_ for _ in ()).throw(RuntimeError("boom")),
        ),
        configured=True,
    )

    asyncio.run(failing.connect())

    assert failing.error == "Falha inesperada ao entrar no Google Drive."
    assert failing.active == "ana@example.com"
    assert failing.busy is False


def test_locked_keyring_shows_the_reason_and_keeps_the_files(
    store: accounts.AccountStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    asyncio.run(_session(store, "ana@example.com").connect())

    def locked() -> list[accounts.Account]:
        raise accounts.VaultError("Chaveiro trancado: desbloqueie e tente de novo.")

    monkeypatch.setattr(store, "list", locked)
    session = _session(store, "ana@example.com")

    assert session.error == "Chaveiro trancado: desbloqueie e tente de novo."
    assert session.accounts == []
    assert store.path_for("ana@example.com").is_file()


def test_configuration_error_reaches_the_user(store: accounts.AccountStore) -> None:
    from xl_utils.shared.drive_auth import DriveConfigError

    session = DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: (_ for _ in ()).throw(
                DriveConfigError("falta o client_id")
            ),
        ),
        configured=True,
    )

    asyncio.run(session.connect())

    assert session.error == "falta o client_id"


def test_listeners_are_notified_on_change(store: accounts.AccountStore) -> None:
    session = _session(store, "ana@example.com")
    calls: list[int] = []
    session.subscribe(lambda: calls.append(1))

    asyncio.run(session.connect())
    session.logout()

    assert len(calls) == 3


def _texts(control: object) -> list[str]:
    if isinstance(control, str):
        return [control]
    if isinstance(control, ft.Text):
        return [str(control.value)]
    found: list[str] = []
    content = getattr(control, "content", None)
    if content is not None:
        found.extend(_texts(content))
    for child in getattr(control, "controls", None) or []:
        found.extend(_texts(child))
    return found


class _FakeWindow(SimpleNamespace):
    width = 0
    height = 0
    min_width = 0
    min_height = 0


class _FakePage:
    def __init__(self) -> None:
        self.window = _FakeWindow()
        self.width: float | None = None
        self.added: list[ft.Control] = []

    def add(self, *controls: ft.Control) -> None:
        self.added.extend(controls)

    def update(self, *_args: object) -> None:
        return None


def test_app_shell_puts_the_drive_menu_at_the_top_right(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    from xl_utils import app
    from xl_utils.shared import settings

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(settings, "load_theme", lambda: "dark")
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)

    page = _FakePage()
    app.main(page)

    shell = page.added[0]
    sidebar = shell.controls[0]
    body = shell.controls[1]
    menu = body.controls[1]
    home = body.controls[0]

    assert isinstance(body, ft.Stack)
    assert home.padding is None
    assert menu.right == 16
    assert menu.top == 18
    assert isinstance(menu.content, ft.MenuBar)
    logo = sidebar.content.controls[0]
    assert not any(isinstance(control, ft.MenuBar) for control in logo.content.controls)
    assert not any("Drive:" in text for text in _texts(home))


class _FakeImporter:
    def __init__(self, *, ok: bool = True) -> None:
        self.pages: list[object] = []
        self.ok = ok

    async def pick(self, page) -> bool:
        self.pages.append(page)
        return self.ok


def test_missing_configuration_blocks_login(store: accounts.AccountStore) -> None:
    calls: list[int] = []

    def authorize() -> accounts.Account:
        calls.append(1)
        return _account("ana@example.com")

    session = DriveSession(
        store=store, deps=DriveDeps(authorize=authorize), configured=False
    )

    asyncio.run(session.connect())

    assert session.error == "Configure o cliente OAuth do Drive antes de entrar."
    assert calls == []
    assert session.accounts == []


def test_import_client_enables_login(
    store: accounts.AccountStore,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    from xl_utils.shared import drive_auth

    monkeypatch.setattr(
        drive_auth, "client_path", lambda: tmp_path / "drive_client.json"
    )
    source = tmp_path / "client_secret_1.json"
    source.write_text(
        json.dumps({"installed": {"client_id": "abc.apps.googleusercontent.com"}}),
        encoding="utf-8",
    )
    session = DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: _account("ana@example.com"),
        ),
        configured=False,
    )

    session.import_client(source)
    asyncio.run(session.connect())

    assert session.configured is True
    assert session.active == "ana@example.com"


def test_import_client_reports_a_bad_file(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    source = tmp_path / "client.json"
    source.write_text("{}", encoding="utf-8")
    session = DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: _account("ana@example.com"),
        ),
        configured=False,
    )

    session.import_client(source)

    assert session.configured is False
    assert session.error is not None
    assert "client_id" in session.error


def test_first_login_imports_the_client_then_connects(
    store: accounts.AccountStore,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    from xl_utils.shared import drive_auth

    monkeypatch.setattr(
        drive_auth, "client_path", lambda: tmp_path / "drive_client.json"
    )
    source = tmp_path / "client_secret_1.json"
    source.write_text(
        json.dumps({"installed": {"client_id": "abc.apps.googleusercontent.com"}}),
        encoding="utf-8",
    )
    session = DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: _account("ana@example.com"),
        ),
        configured=False,
    )

    class _Importer:
        async def pick(self, _page) -> bool:
            session.import_client(source)
            return session.configured

    menu = TopMenu(session, importer=_Importer())
    asyncio.run(menu._login_with_client(object()))

    assert session.active == "ana@example.com"
    assert session.accounts[0].email == "ana@example.com"


def test_first_login_stops_when_the_picker_is_cancelled(
    store: accounts.AccountStore,
) -> None:
    session = DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: _account("ana@example.com"),
        ),
        configured=False,
    )
    menu = TopMenu(session, importer=_FakeImporter(ok=False))

    asyncio.run(menu._login_with_client(object()))

    assert session.active is None
    assert session.accounts == []
    assert session.error is None


class _FakeClient:
    """Cliente da Drive API com conteudo fixo, sem rede."""

    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[str] = []
        self.downloads: list[str] = []
        self.files = {
            "video": DriveFile(id="video", name="aula.mp4", mime_type="video/mp4"),
            "pdf": DriveFile(id="pdf", name="autos.pdf", mime_type=PDF_MIME),
            "solto": DriveFile(
                id="solto",
                name="AGENDA.xlsx",
                mime_type="application/octet-stream",
            ),
        }

    def metadata(self, file_id: str) -> DriveFile:
        self.calls.append(file_id)
        return self.files.get(file_id) or DriveFile(
            id=file_id,
            name="AGENDA.xlsx",
            mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    def payload(self, file: DriveFile) -> tuple[bytes, str]:
        self.downloads.append(file.id)
        if self.fail:
            raise DriveApiError("falha fictícia")
        return b"conteudo", file.name


def _drive_session(
    store: accounts.AccountStore,
    cache_root,
    picked: drive_pick.PickedFiles,
    *,
    fail: bool = False,
) -> tuple[DriveSession, _FakeClient, list[dict[str, object]]]:
    calls: list[dict[str, object]] = []

    def picker(**kwargs: object) -> drive_pick.PickedFiles:
        calls.append(kwargs)
        return picked

    session = DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: _account("ana@example.com"),
            picker=picker,
            cache_root=cache_root,
        ),
        configured=True,
    )
    asyncio.run(session.connect())
    client = _FakeClient(fail=fail)
    session.service.deps.client_for_pick = lambda _token: client
    return session, client, calls


def test_open_from_drive_leaves_a_local_copy_with_the_real_name(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    session, client, calls = _drive_session(
        store,
        tmp_path,
        drive_pick.PickedFiles(ids=("id-1",), access_token="curto"),
    )

    paths = asyncio.run(session.open_from_drive())

    assert [path.name for path in paths] == ["AGENDA.xlsx"]
    assert paths[0].read_bytes() == b"conteudo"
    assert paths[0].parent.parent == tmp_path
    assert client.calls == ["id-1"]
    options = dict(calls[0])
    assert isinstance(options.pop("cancel"), threading.Event)
    assert options == {
        "multiple": False,
        "mimetypes": SPREADSHEET_MIMES,
        "login_hint": "ana@example.com",
    }
    assert session.error is None


def test_open_from_drive_asks_for_multiple_when_the_tool_accepts_it(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    session, _, calls = _drive_session(
        store,
        tmp_path,
        drive_pick.PickedFiles(ids=("id-1",), access_token="curto"),
    )

    asyncio.run(session.open_from_drive(multiple=True))

    assert calls[0]["multiple"] is True


def test_cancelled_picker_is_silent(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    cache = tmp_path / "cache"
    session, _, _ = _drive_session(store, cache, drive_pick.PickedFiles())

    paths = asyncio.run(session.open_from_drive())

    assert paths == []
    assert session.error is None
    assert not cache.exists()


def test_download_failure_is_reported_and_cleans_the_cache(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    cache = tmp_path / "cache"
    session, _, _ = _drive_session(
        store,
        cache,
        drive_pick.PickedFiles(ids=("id-1",), access_token="curto"),
        fail=True,
    )

    paths = asyncio.run(session.open_from_drive())

    assert paths == []
    assert session.error == "falha fictícia"
    assert list(cache.iterdir()) == []


def test_open_from_drive_without_an_account_explains(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    calls: list[object] = []
    session = DriveSession(
        store=store,
        deps=DriveDeps(
            picker=lambda **kwargs: calls.append(kwargs),
            cache_root=tmp_path,
        ),
        configured=True,
    )

    paths = asyncio.run(session.open_from_drive())

    assert paths == []
    assert session.error == "Entre no Google Drive para abrir uma planilha de lá."
    assert calls == []


def test_open_from_drive_is_ignored_while_busy(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    session, _, calls = _drive_session(
        store,
        tmp_path,
        drive_pick.PickedFiles(ids=("id-1",), access_token="curto"),
    )
    session.busy = True

    paths = asyncio.run(session.open_from_drive())

    assert paths == []
    assert calls == []


def test_a_file_that_is_not_a_spreadsheet_is_refused_before_download(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    cache = tmp_path / "cache"
    session, client, _ = _drive_session(
        store,
        cache,
        drive_pick.PickedFiles(ids=("id-1", "video"), access_token="curto"),
    )

    paths = asyncio.run(session.open_from_drive(multiple=True))

    assert paths == []
    assert client.downloads == []
    assert session.error is not None
    assert "aula.mp4" in session.error
    assert not cache.exists()


def test_a_spreadsheet_with_a_generic_mime_is_accepted_by_its_extension(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    session, client, _ = _drive_session(
        store,
        tmp_path,
        drive_pick.PickedFiles(ids=("solto",), access_token="curto"),
    )

    paths = asyncio.run(session.open_from_drive())

    assert [path.name for path in paths] == ["AGENDA.xlsx"]
    assert client.downloads == ["solto"]


def test_pdf_only_passes_when_the_tool_accepts_it(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    session, client, calls = _drive_session(
        store,
        tmp_path,
        drive_pick.PickedFiles(ids=("pdf",), access_token="curto"),
    )

    refused = asyncio.run(session.open_from_drive())
    accepted = asyncio.run(
        session.open_from_drive(mimetypes=(*SPREADSHEET_MIMES, PDF_MIME))
    )

    assert refused == []
    assert [path.name for path in accepted] == ["autos.pdf"]
    assert calls[1]["mimetypes"] == (*SPREADSHEET_MIMES, PDF_MIME)


# --- Picker JS (ADR 0026) ---------------------------------------------------

_PICKER = PickerConfig(
    api_key="AIzaFicticia-0123456789abcdefghijklmno",
    project_number="123456789012",
)


def _web_session(
    store: accounts.AccountStore,
    cache_root,
    *,
    web_picker,
    token_for=lambda _account: "acesso-da-conta",
    config: PickerConfig | None = _PICKER,
) -> tuple[DriveSession, list[dict[str, object]]]:
    desktop: list[dict[str, object]] = []

    def picker(**kwargs: object) -> drive_pick.PickedFiles:
        desktop.append(kwargs)
        return drive_pick.PickedFiles()

    session = DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: _account("ana@example.com"),
            picker=picker,
            web_picker=web_picker,
            picker_config=lambda: config,
            token_for=token_for,
            cache_root=cache_root,
        ),
        configured=True,
    )
    asyncio.run(session.connect())
    session.service.deps.client_factory = lambda _account: _FakeClient()
    return session, desktop


def test_with_a_picker_key_the_js_picker_uses_the_account_token(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    calls: list[tuple[PickerConfig, str, dict[str, object]]] = []

    def web_picker(config, token, **kwargs):
        calls.append((config, token, kwargs))
        return drive_pick.PickedFiles(ids=("id-1",))

    session, desktop = _web_session(store, tmp_path, web_picker=web_picker)

    paths = asyncio.run(session.open_from_drive())

    assert [path.name for path in paths] == ["AGENDA.xlsx"]
    assert desktop == []
    config, token, options = calls[0]
    assert config == _PICKER
    assert token == "acesso-da-conta"
    assert options["mimetypes"] == SPREADSHEET_MIMES
    assert "login_hint" not in options


def test_without_a_picker_key_the_desktop_picker_is_used(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    web: list[object] = []
    session, desktop = _web_session(
        store,
        tmp_path,
        web_picker=lambda *args, **_kwargs: web.append(args),
        config=None,
    )

    asyncio.run(session.open_from_drive())

    assert web == []
    assert desktop[0]["login_hint"] == "ana@example.com"


def test_a_refused_token_is_a_message_before_the_browser_opens(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    web: list[object] = []

    def refused(_account: accounts.Account) -> str:
        raise drive_auth.DriveAuthError("O Google recusou a renovação desta conta.")

    session, _ = _web_session(
        store,
        tmp_path,
        web_picker=lambda *args, **_kwargs: web.append(args),
        token_for=refused,
    )

    paths = asyncio.run(session.open_from_drive())

    assert paths == []
    assert web == []
    assert session.error == "O Google recusou a renovação desta conta."


def test_a_half_filled_picker_config_is_explained(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    def broken() -> PickerConfig | None:
        raise drive_auth.DriveConfigError("drive_picker.json: preencha os dois.")

    session = DriveSession(
        store=store,
        deps=DriveDeps(
            authorize=lambda: _account("ana@example.com"),
            picker_config=broken,
            cache_root=tmp_path,
        ),
        configured=True,
    )
    asyncio.run(session.connect())

    asyncio.run(session.open_from_drive())

    assert session.error == "drive_picker.json: preencha os dois."


def test_cancel_pick_releases_the_waiting_picker(
    store: accounts.AccountStore,
    tmp_path,
) -> None:
    def web_picker(_config, _token, *, cancel, **_kwargs):
        session.cancel_pick()
        assert cancel.is_set()
        return drive_pick.PickedFiles()

    session, _ = _web_session(store, tmp_path, web_picker=web_picker)

    paths = asyncio.run(session.open_from_drive())

    assert paths == []
    assert session.error is None
    session.cancel_pick()  # sem escolha em curso: nada a fazer


def test_drive_item_with_an_image_mime_has_an_image_suffix() -> None:
    from xl_utils.shared.drive import DriveFile

    item = DriveFile(id="1", name="foto", mime_type="image/jpeg")

    assert item.suffix == ".jpg"
    assert item.accepted_by(("image/jpeg",))
    assert not item.accepted_by(("application/pdf",))
