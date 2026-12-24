#!/usr/bin/env python
"""App no ``--web`` com perfil isolado e seletores de arquivo trocados por fila.

Para conferir telas no navegador sem tocar nas preferências e plugins reais. A
``pasta`` (em geral ``artifacts/spike_sNN``, fora do Git) guarda ``profile/``
(dados do app) e ``picks.txt``: cada seletor de arquivo, de salvar ou de pasta
consome a primeira linha. Caminhos separados por ``|`` viram seleção múltipla.

Uso:
    uv run python scripts/web_isolado.py artifacts/spike_s48
    uv run python scripts/web_isolado.py artifacts/spike_s28 --porta 8562 --atraso 2
"""

from __future__ import annotations

import argparse
import os
import time
from pathlib import Path
from types import SimpleNamespace


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pasta", type=Path, help="pasta com profile/ e picks.txt")
    parser.add_argument("--porta", type=int, default=8558)
    parser.add_argument(
        "--atraso",
        type=float,
        default=0.0,
        help="segundos a mais por arquivo na leitura das abas (ver o progresso)",
    )
    return parser.parse_args()


def _pop(queue: Path) -> str:
    lines = queue.read_text(encoding="utf-8").splitlines() if queue.exists() else []
    if not lines:
        print("[isolado] fila vazia", flush=True)
        return ""
    queue.write_text("".join(f"{line}\n" for line in lines[1:]), encoding="utf-8")
    print(f"[isolado] pick -> {lines[0]}", flush=True)
    return lines[0].strip()


def _fake_pickers(queue: Path) -> None:
    import flet as ft

    async def pick_files(_self, *_args, **_kwargs):
        return [
            SimpleNamespace(path=path, name=Path(path).name, size=0)
            for path in _pop(queue).split("|")
            if path
        ]

    async def pick_one(_self, *_args, **_kwargs):
        return _pop(queue) or None

    ft.FilePicker.pick_files = pick_files
    ft.FilePicker.save_file = pick_one
    ft.FilePicker.get_directory_path = pick_one


def _log_plugin_questions() -> None:
    """Mostra quando a thread do plugin para numa pergunta e quando volta."""
    from xl_utils.shared.plugins import ui_bridge

    wait = ui_bridge.PendingAsk._wait

    def logged_wait(self):
        print("[isolado] thread esperando", flush=True)
        try:
            return wait(self)
        finally:
            print("[isolado] thread acordou", flush=True)

    ui_bridge.PendingAsk._wait = logged_wait


def _slow_sheets(seconds: float) -> None:
    from xl_utils.ui.components import tool_inputs

    list_sheets = tool_inputs.list_sheets

    def slow_list_sheets(*args, **kwargs):
        time.sleep(seconds)
        return list_sheets(*args, **kwargs)

    tool_inputs.list_sheets = slow_list_sheets


def main() -> None:
    args = _arguments()
    folder = args.pasta.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    # Antes de importar o app: a pasta de dados passa a ser a do perfil isolado.
    os.environ["LOCALAPPDATA"] = str(folder / "profile")
    # O Flet abriria também o navegador padrão; aqui só o endereço é usado.
    os.environ.setdefault("FLET_FORCE_WEB_SERVER", "true")

    _fake_pickers(folder / "picks.txt")
    _log_plugin_questions()
    if args.atraso:
        _slow_sheets(args.atraso)

    from xl_utils.app import run

    run(["--web", "--port", str(args.porta)])


if __name__ == "__main__":
    main()
