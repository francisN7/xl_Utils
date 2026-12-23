"""Cópia da ``data/`` de um plugin para a pasta do app."""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

import pytest

from xl_utils.core.plugins.errors import InstallError
from xl_utils.shared.plugins import backups


def plugin_folder(tmp_path: Path, files: dict[str, str] | None = None) -> Path:
    folder = tmp_path / "plugins" / "autor.teste"
    (folder / "data").mkdir(parents=True)
    for name, text in (files or {}).items():
        path = folder / "data" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return folder


class FixedClock(datetime):
    @classmethod
    def now(cls, tz=None):  # noqa: ARG003  # assinatura de datetime.now
        return cls(2026, 12, 23, 14, 30, 0)


def test_saves_a_faithful_copy_even_with_broken_manifest(tmp_path: Path) -> None:
    folder = plugin_folder(tmp_path, {"a.txt": "um", "sub/b.txt": "dois"})
    (folder / "plugin.toml").write_text("isto não é toml [", encoding="utf-8")
    root = tmp_path / "backups"

    saved = backups.save_data(folder, name="Teste", version="1.0.0", root=root)

    assert saved.parent == root
    assert saved.name.startswith("autor.teste-")
    assert (saved / "data" / "a.txt").read_text(encoding="utf-8") == "um"
    assert (saved / "data" / "sub" / "b.txt").read_text(encoding="utf-8") == "dois"
    record = json.loads((saved / "backup.json").read_text(encoding="utf-8"))
    assert record.pop("saved_at")
    assert record == {"id": "autor.teste", "name": "Teste", "version": "1.0.0"}
    assert (folder / "data" / "a.txt").read_text(encoding="utf-8") == "um"


def test_two_copies_in_the_same_second_keep_both(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(backups, "datetime", FixedClock)
    folder = plugin_folder(tmp_path, {"a.txt": "um"})
    root = tmp_path / "backups"

    first = backups.save_data(folder, root=root)
    second = backups.save_data(folder, root=root)

    assert first.name == "autor.teste-20261223-143000"
    assert second.name == "autor.teste-20261223-143000-2"


def test_copy_survives_removing_the_plugin(tmp_path: Path) -> None:
    folder = plugin_folder(tmp_path, {"a.txt": "um"})
    saved = backups.save_data(folder, root=tmp_path / "backups")

    shutil.rmtree(folder)

    assert (saved / "data" / "a.txt").is_file()


def test_empty_data_is_refused(tmp_path: Path) -> None:
    folder = plugin_folder(tmp_path)

    assert not backups.has_data(folder)
    with pytest.raises(InstallError) as caught:
        backups.save_data(folder, root=tmp_path / "backups")
    assert caught.value.code == "no_data"
    assert not (tmp_path / "backups").exists()


def test_failure_in_the_middle_leaves_nothing(tmp_path: Path, monkeypatch) -> None:
    folder = plugin_folder(tmp_path, {"a.txt": "um"})
    root = tmp_path / "backups"

    def broken(_source, target, **_kwargs):
        Path(target).mkdir()
        raise OSError("disco cheio")

    monkeypatch.setattr(backups.shutil, "copytree", broken)

    with pytest.raises(InstallError) as caught:
        backups.save_data(folder, root=root)
    assert caught.value.code == "backup_failed"
    assert list(root.iterdir()) == []


@pytest.mark.parametrize("linked", ["plugin", "data"])
def test_linked_folders_are_refused(tmp_path: Path, linked: str) -> None:
    folder = plugin_folder(tmp_path, {"a.txt": "um"})
    target = folder if linked == "plugin" else folder / "data"
    real = tmp_path / "real"
    target.rename(real)
    try:
        target.symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("sem permissão para criar link")

    assert not backups.has_data(folder)
    with pytest.raises(InstallError) as caught:
        backups.save_data(folder, root=tmp_path / "backups")
    assert caught.value.code == "entry_unsafe"


def test_default_root_is_inside_the_app_folder(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert backups.backups_root() == tmp_path / "xl_utils" / "backups"
