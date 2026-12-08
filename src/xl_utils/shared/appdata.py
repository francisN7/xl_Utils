"""Pasta de dados do aplicativo e gravação atômica, numa fonte só.

``%LOCALAPPDATA%/xl_utils`` no Windows; ``~/.xl_utils`` nos demais sistemas.
O ambiente é lido a cada chamada para que os testes isolem a pasta com
``LOCALAPPDATA``.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

APP_DIR = "xl_utils"


def app_dir() -> Path:
    """Devolve a pasta do app, sem criá-la (quem grava cria)."""
    local = os.environ.get("LOCALAPPDATA")
    return Path(local) / APP_DIR if local else Path.home() / f".{APP_DIR}"


def write_atomic(path: Path, data: bytes) -> None:
    """Grava num temporário único ao lado e troca de uma vez.

    Quem lê nunca vê metade; duas gravações não disputam o mesmo temporário;
    se algo falhar, o temporário é apagado e o original fica intacto.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(
        dir=path.parent, prefix=f"{path.name}.", suffix=".tmp"
    )
    temporary = Path(name)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(OSError):
            temporary.unlink()
        raise


def write_json_atomic(path: Path, data: Any) -> None:
    """Grava ``data`` como JSON UTF-8 legível, de forma atômica."""
    write_atomic(path, json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
