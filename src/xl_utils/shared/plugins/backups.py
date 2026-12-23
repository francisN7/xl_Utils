"""Cópias da pasta ``data/`` de um plugin, guardadas na pasta do app.

Entrada: pasta de um plugin instalado, mesmo com o manifesto ilegível.
Saída: ``backups/<plugin>-<AAAAMMDD-HHMMSS>/`` com ``data/`` e ``backup.json``.
Erros: ``InstallError`` com código estável. O plugin não é alterado.
"""

from __future__ import annotations

import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from xl_utils.core.plugins.errors import InstallError
from xl_utils.shared.appdata import app_dir, write_json_atomic
from xl_utils.shared.plugins.install import ensure_space, is_junction
from xl_utils.shared.plugins.swap import data_size, remove_tree

BACKUPS_DIR = "backups"
RECORD_FILE = "backup.json"


def backups_root() -> Path:
    """Devolve a pasta das cópias, sem criá-la."""
    return app_dir() / BACKUPS_DIR


def has_data(plugin_dir: Path) -> bool:
    """Diz se há o que copiar: ``data/`` real (não link) com algum arquivo."""
    data = plugin_dir / "data"
    if _is_link(plugin_dir) or _is_link(data) or not data.is_dir():
        return False
    return any(names for _folder, _dirs, names in os.walk(data))


def save_data(
    plugin_dir: Path,
    *,
    name: str = "",
    version: str = "",
    root: Path | None = None,
) -> Path:
    """Copia ``data/`` e devolve a pasta da cópia, que só aparece completa."""
    if _is_link(plugin_dir) or _is_link(plugin_dir / "data"):
        raise InstallError("entry_unsafe", f"{plugin_dir} é link ou junction.")
    if not has_data(plugin_dir):
        raise InstallError("no_data", f"Sem dados em {plugin_dir.name}.")
    base = root if root is not None else backups_root()
    staging = base / f".tmp-{uuid.uuid4().hex}"
    now = datetime.now().astimezone()
    try:
        staging.mkdir(parents=True)
        ensure_space(staging, data_size(plugin_dir))
        shutil.copytree(plugin_dir / "data", staging / "data", symlinks=True)
        write_json_atomic(
            staging / RECORD_FILE,
            {
                "id": plugin_dir.name,
                "name": name,
                "version": version,
                "saved_at": now.isoformat(timespec="seconds"),
            },
        )
        target = _free_name(base, f"{plugin_dir.name}-{now:%Y%m%d-%H%M%S}")
        os.replace(staging, target)
    except OSError as error:
        raise InstallError(
            "backup_failed",
            f"Falha ao copiar os dados de {plugin_dir.name}: {error}",
        ) from error
    finally:
        if staging.exists():
            remove_tree(staging)
    return target


def _is_link(path: Path) -> bool:
    return path.is_symlink() or is_junction(path)


def _free_name(base: Path, stem: str) -> Path:
    target, number = base / stem, 1
    while os.path.lexists(target):
        number += 1
        target = base / f"{stem}-{number}"
    return target
