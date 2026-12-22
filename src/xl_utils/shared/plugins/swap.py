"""Troca a versão instalada de um plugin sem perder ``data/`` (ADR 0042).

A versão antiga fica em ``.staging/previous/<id>`` até a nova estar no lugar;
se o app cair entre as duas trocas, ``recover`` a devolve.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import stat
import threading
from collections.abc import Callable
from pathlib import Path

PREVIOUS_DIR = "previous"

# Impede que ``recover`` devolva a versão antiga no meio de uma troca.
_LOCK = threading.Lock()


def replace_installed(
    staging: Path,
    target: Path,
    previous_root: Path,
    promote: Callable[[Path, Path], None],
) -> None:
    """Põe ``staging`` no lugar de ``target``, levando junto o ``data/`` antigo.

    Falha em qualquer passo levanta ``OSError`` e mantém a versão antiga.
    """
    # Cópia fora do lock: a listagem de plugins não espera por ela.
    data = target / "data"
    if data.is_dir():
        shutil.copytree(data, staging / "data", symlinks=True, dirs_exist_ok=True)
    previous = previous_root / target.name
    with _LOCK:
        previous_root.mkdir(parents=True, exist_ok=True)
        os.replace(target, previous)
        try:
            promote(staging, target)
        except BaseException:
            # Não deixa a volta encobrir o erro; o que sobrar, ``recover`` devolve.
            with contextlib.suppress(OSError):
                os.replace(previous, target)
            _prune(previous_root)
            raise
    # A nova já está no lugar: sobra da antiga sai no próximo ``recover``.
    with contextlib.suppress(OSError):
        remove_tree(previous)
    _prune(previous_root)


def recover(base: Path, previous_root: Path) -> None:
    """Devolve a versão antiga sem substituta e apaga a que já foi trocada."""
    with _LOCK:
        if not previous_root.is_dir():
            return
        for previous in previous_root.iterdir():
            target = base / previous.name
            try:
                if os.path.lexists(target):
                    remove_tree(previous)
                else:
                    os.replace(previous, target)
            except OSError:
                continue  # fica guardada para a próxima tentativa
        _prune(previous_root)


def discard_previous(previous_root: Path, plugin_id: str) -> None:
    """Apaga a versão antiga guardada, para ela não voltar após desinstalar."""
    with _LOCK:
        previous = previous_root / plugin_id
        if os.path.lexists(previous):
            remove_tree(previous)
        _prune(previous_root)


def remove_tree(path: Path) -> None:
    """``rmtree`` que também apaga arquivos somente leitura (Windows)."""
    shutil.rmtree(path, onexc=_remove_readonly)


def data_size(plugin_dir: Path) -> int:
    """Soma, em bytes, os arquivos de ``data/`` sem seguir links."""
    return sum(
        os.lstat(os.path.join(folder, name)).st_size
        for folder, _dirs, names in os.walk(plugin_dir / "data")
        for name in names
    )


def _remove_readonly(
    function: Callable[..., object],
    path: str,
    error: BaseException,
) -> None:
    if isinstance(error, PermissionError):
        os.chmod(path, stat.S_IWRITE)
        function(path)
        return
    raise error


def _prune(previous_root: Path) -> None:
    try:
        previous_root.rmdir()
    except OSError:
        return
