"""Fonte única da pasta do app e da gravação atômica (S41d, C5/C6)."""

import json
import os
from pathlib import Path

import pytest

from xl_utils.shared import accounts, appdata, drive_auth, settings
from xl_utils.shared.plugins import plugins_root


def test_app_dir_uses_localappdata(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert appdata.app_dir() == tmp_path / "xl_utils"


def test_app_dir_falls_back_to_home(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)

    assert appdata.app_dir() == tmp_path / ".xl_utils"


def test_every_app_path_lives_in_app_dir(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    base = appdata.app_dir()

    assert settings.settings_path().parent == base
    assert accounts.default_root().parent == base
    assert drive_auth.client_path().parent == base
    assert plugins_root().parent == base


def test_write_json_atomic_leaves_no_temporary(tmp_path: Path) -> None:
    target = tmp_path / "pasta" / "dados.json"

    appdata.write_json_atomic(target, {"nome": "Água"})

    assert json.loads(target.read_text(encoding="utf-8")) == {"nome": "Água"}
    assert list(target.parent.glob("*.tmp")) == []


def test_failed_replace_removes_temporary_and_keeps_original(
    monkeypatch, tmp_path: Path
) -> None:
    target = tmp_path / "dados.json"
    target.write_bytes(b"antigo")

    def broken(*_args: object) -> None:
        raise OSError("disco cheio")

    monkeypatch.setattr(os, "replace", broken)

    with pytest.raises(OSError, match="disco cheio"):
        appdata.write_atomic(target, b"novo")

    assert target.read_bytes() == b"antigo"
    assert list(tmp_path.glob("*.tmp")) == []
