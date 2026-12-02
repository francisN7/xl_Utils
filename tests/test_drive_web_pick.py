"""Picker JavaScript do Drive: config e página local, sem tocar na internet."""

from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from xl_utils.shared import drive_web_pick
from xl_utils.shared.drive import FOLDER_MIME, SPREADSHEET_MIMES
from xl_utils.shared.drive_auth import DriveAuthError, DriveConfigError
from xl_utils.shared.drive_pick import PickedFiles
from xl_utils.shared.drive_web_pick import (
    MAX_EVENT_BYTES,
    PickerConfig,
    load_picker_config,
    pick_in_browser,
    picker_path,
)

API_KEY = "AIzaFicticia-0123456789abcdefghijklmno"


def _write(path: Path, **fields: object) -> Path:
    path.write_text(json.dumps(fields), encoding="utf-8")
    return path


def test_the_packaged_model_is_empty_and_means_desktop_picker() -> None:
    assert load_picker_config() is None


def test_the_local_file_beside_the_oauth_client_wins() -> None:
    picker_path().parent.mkdir(parents=True, exist_ok=True)
    _write(picker_path(), api_key=API_KEY, project_number="123456789012")

    config = load_picker_config()

    assert config == PickerConfig(api_key=API_KEY, project_number="123456789012")


def test_a_numeric_project_number_in_json_is_accepted(tmp_path: Path) -> None:
    path = _write(tmp_path / "p.json", api_key=API_KEY, project_number=123456789012)

    config = load_picker_config(path)

    assert config is not None
    assert config.project_number == "123456789012"


@pytest.mark.parametrize(
    "fields",
    [
        {"api_key": API_KEY, "project_number": ""},
        {"api_key": "", "project_number": "123"},
        {"api_key": "curta", "project_number": "123"},
        {"api_key": API_KEY, "project_number": "meu-projeto"},
    ],
)
def test_half_filled_or_malformed_config_is_a_clear_error(
    tmp_path: Path,
    fields: dict[str, str],
) -> None:
    path = _write(tmp_path / "p.json", **fields)

    with pytest.raises(DriveConfigError) as caught:
        load_picker_config(path)

    assert API_KEY not in str(caught.value)


def test_invalid_json_is_a_config_error(tmp_path: Path) -> None:
    path = tmp_path / "p.json"
    path.write_text("{", encoding="utf-8")

    with pytest.raises(DriveConfigError):
        load_picker_config(path)


def test_the_api_key_never_shows_in_repr() -> None:
    config = PickerConfig(api_key=API_KEY, project_number="1")

    assert API_KEY not in repr(config)


# --- Picker JS: página e servidor local -------------------------------------

TOKEN = "ya29.token-ficticio-que-nunca-pode-vazar"
CONFIG = PickerConfig(api_key=API_KEY, project_number="123456789012")


class _Browser:
    """Navegador falso: abre a página e manda um evento, como a página faria."""

    def __init__(self, event: object | None = None, **request: object) -> None:
        self.event = event
        self.request = request
        self.page = ""
        self.statuses: list[int] = []
        self.finished = threading.Event()

    def __call__(self, url: str) -> None:
        threading.Thread(target=self._run, args=(url,), daemon=True).start()

    def _run(self, url: str) -> None:
        try:
            self.page = _get(url)
            if self.event is None:
                return
            done = url.split("/p/")[0] + _config_of(self.page)["done"]
            body = (
                self.event if isinstance(self.event, bytes) else json.dumps(self.event)
            )
            self.statuses.append(_post(done, body, **self.request))
        finally:
            self.finished.set()

    def answered(self) -> list[int]:
        """Status das respostas, depois que a thread do navegador terminou."""
        assert self.finished.wait(5)
        return self.statuses


def _get(url: str, headers: dict[str, str] | None = None) -> str:
    request = Request(url, headers=headers or {})
    with urlopen(request, timeout=5) as response:
        return response.read().decode("utf-8")


def _post(url: str, body: str | bytes, *, headers: dict[str, str] | None = None) -> int:
    data = body.encode() if isinstance(body, str) else body
    request = Request(url, data=data, method="POST", headers=headers or {})
    try:
        with urlopen(request, timeout=5) as response:
            return response.status
    except HTTPError as error:
        return error.code


def _config_of(page: str) -> dict[str, object]:
    match = re.search(r"const CONFIG = (.*);\n", page)
    assert match is not None
    return json.loads(match.group(1))


def _pick(
    monkeypatch: pytest.MonkeyPatch,
    browser: object,
    **kwargs: object,
) -> PickedFiles:
    monkeypatch.setattr(drive_web_pick, "open_in_browser", browser)
    kwargs.setdefault("timeout", 5)
    return pick_in_browser(CONFIG, TOKEN, **kwargs)


@pytest.fixture(autouse=True)
def _no_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")


def test_the_chosen_ids_come_back_without_a_second_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    browser = _Browser({"ids": ["id-1", "id-2"]})

    picked = _pick(monkeypatch, browser, multiple=True)

    assert picked.ids == ("id-1", "id-2")
    assert picked.access_token == ""
    assert browser.answered() == [204]


def test_the_file_view_opens_in_my_drive_with_folders_and_only_spreadsheets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    browser = _Browser({"ids": ["id-1"]})

    _pick(monkeypatch, browser)

    config = _config_of(browser.page)
    assert set(str(config["mimes"]).split(",")) == {*SPREADSHEET_MIMES, FOLDER_MIME}
    assert config["folders"] is False
    assert config["multiple"] is False
    assert config["appId"] == "123456789012"
    assert 'ViewId.DOCS)\n          .setParent("root").setIncludeFolders(true)' in (
        browser.page
    )


def test_the_folder_view_selects_folders_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    browser = _Browser({"ids": ["pasta"]})

    picked = _pick(monkeypatch, browser, folders=True)

    config = _config_of(browser.page)
    assert picked.ids == ("pasta",)
    assert config["mimes"] == FOLDER_MIME
    assert config["folders"] is True
    assert "setSelectFolderEnabled(true)" in browser.page


def test_a_token_cannot_close_the_script_tag(monkeypatch: pytest.MonkeyPatch) -> None:
    hostile = "x</script><script>alert(1)</script>&amp;"
    browser = _Browser({"ids": ["id-1"]})
    monkeypatch.setattr(drive_web_pick, "open_in_browser", browser)

    pick_in_browser(CONFIG, hostile, timeout=5)

    assert "</script><script>alert" not in browser.page
    assert _config_of(browser.page)["token"] == hostile


def test_the_page_is_never_cached_nor_sends_a_referrer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    headers: dict[str, str] = {}

    def browser(url: str) -> None:
        def run() -> None:
            with urlopen(url, timeout=5) as response:
                headers.update(response.headers.items())
                page = response.read().decode("utf-8")
            done = url.split("/p/")[0] + str(_config_of(page)["done"])
            _post(done, '{"cancel": true}')

        threading.Thread(target=run, daemon=True).start()

    _pick(monkeypatch, browser)

    assert headers["Cache-Control"] == "no-store"
    assert headers["Referrer-Policy"] == "no-referrer"


@pytest.mark.parametrize("event", [{"cancel": True}, b'{"cancel":true}'])
def test_cancelling_or_closing_the_tab_is_not_an_error(
    monkeypatch: pytest.MonkeyPatch,
    event: object,
) -> None:
    picked = _pick(monkeypatch, _Browser(event))

    assert picked.cancelled is True


def test_the_app_can_cancel_while_the_page_waits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cancel = threading.Event()
    threading.Timer(0.2, cancel.set).start()
    started = time.monotonic()

    picked = _pick(monkeypatch, _Browser(), cancel=cancel, timeout=30)

    assert picked.cancelled is True
    assert time.monotonic() - started < 5


def test_a_picker_that_fails_to_load_is_a_clear_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(DriveAuthError, match="conexão"):
        _pick(monkeypatch, _Browser({"error": "load"}))


def test_silence_ends_in_a_timeout_that_never_shows_the_token(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(DriveAuthError) as caught:
        _pick(monkeypatch, _Browser(), timeout=1)

    assert "não respondeu" in str(caught.value)
    assert TOKEN not in str(caught.value)
    assert TOKEN not in capsys.readouterr().err


@pytest.mark.parametrize(
    "event",
    [
        {"ids": ["id-1", "id-2"]},
        {"ids": ["../etc"]},
        {"ids": []},
        b"nao e json",
    ],
)
def test_a_malformed_answer_is_refused_and_does_not_end_the_wait(
    monkeypatch: pytest.MonkeyPatch,
    event: object,
) -> None:
    browser = _Browser(event)

    with pytest.raises(DriveAuthError):
        _pick(monkeypatch, browser, timeout=1)

    assert browser.answered() == [400]


def test_another_host_or_origin_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    statuses: list[int] = []

    def browser(url: str) -> None:
        def run() -> None:
            for headers in (
                {"Host": "evil.example"},
                {"Origin": "http://evil.example"},
            ):
                try:
                    _get(url, headers)
                except HTTPError as error:
                    statuses.append(error.code)

        threading.Thread(target=run, daemon=True).start()

    with pytest.raises(DriveAuthError):
        _pick(monkeypatch, browser, timeout=1)

    assert statuses == [403, 403]


def test_a_wrong_nonce_is_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    codes: list[int] = []

    def browser(url: str) -> None:
        def run() -> None:
            try:
                _get(url + "x")
            except HTTPError as error:
                codes.append(error.code)

        threading.Thread(target=run, daemon=True).start()

    with pytest.raises(DriveAuthError):
        _pick(monkeypatch, browser, timeout=1)

    assert codes == [404]


def test_an_oversized_event_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    browser = _Browser(b"{" + b" " * (MAX_EVENT_BYTES + 1) + b"}")

    with pytest.raises(DriveAuthError):
        _pick(monkeypatch, browser, timeout=1)

    assert browser.answered() == [413]
