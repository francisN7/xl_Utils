"""Executa um plugin instalado a partir dos dados da página."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from xl_utils.core.paths import default_output_dir, safe_file_part
from xl_utils.core.plugins.errors import PluginError
from xl_utils.core.save import SaveItem
from xl_utils.shared.log import RunLog
from xl_utils.shared.plugins.api import PluginRequest, PluginResult
from xl_utils.shared.plugins.install import InstalledPlugin
from xl_utils.shared.plugins.loader import PluginLoader
from xl_utils.shared.plugins.reader import WorkbookReader
from xl_utils.shared.plugins.ui_bridge import (
    AskCancelled,
    PluginUI,
    Present,
    UiBridge,
    UnavailableUI,
)
from xl_utils.shared.progress import CancelToken, NullReporter, ProgressReporter

# ``request.ui`` nasceu na 2.3 e segue na 3.
SCREENS_API = (2, 3)


@dataclass(frozen=True, slots=True)
class PluginOutcome:
    """Saída já validada, no formato que a página sabe exibir."""

    frames: dict[str, pd.DataFrame]
    message: str
    save_items: tuple[SaveItem, ...]


def save_items_for(
    plugin: InstalledPlugin,
    title: str,
    outcome: PluginOutcome,
    *,
    files: Sequence[Path],
    inputs: Mapping[str, Path],
) -> list[SaveItem]:
    """Itens a salvar: os do plugin ou um livro único com as tabelas.

    O livro único se chama ``<título>_<versão>.xlsx`` e vai para ``output/``
    ao lado da primeira fonte (arquivos, depois entradas nomeadas); sem
    nenhuma, para ``output/`` na pasta atual.
    """
    if outcome.save_items:
        return list(outcome.save_items)
    if not outcome.frames:
        return []
    sources = list(files) or list(inputs.values())
    output_dir = default_output_dir(sources[0]) if sources else Path.cwd() / "output"
    return [
        SaveItem(
            suggested_name=f"{safe_file_part(title)}_{plugin.version}.xlsx",
            sheets=dict(outcome.frames),
            output_dir=output_dir,
        )
    ]


def execute_plugin(
    plugin: InstalledPlugin,
    *,
    loader: PluginLoader,
    files: Sequence[Path],
    inputs: Mapping[str, Path],
    sheets: Mapping[Path, Sequence[str]],
    options: Mapping[str, object],
    log: RunLog,
    progress: ProgressReporter | NullReporter,
    token: CancelToken,
    app_version: str,
    present: Present | None = None,
    on_rows: Callable[[int], None] | None = None,
) -> PluginOutcome:
    """Importa o plugin (uma vez) e chama ``run`` fora da UI thread.

    ``present`` desenha as telas pedidas por ``request.ui``; sem ele, ``ask``
    falha. Cancelar uma tela encerra a execução sem resultado. ``on_rows`` recebe
    o total de linhas lidas dos arquivos da tela.
    """
    loaded = loader.load(plugin)
    selection = {path: tuple(names) for path, names in sheets.items()}
    request = PluginRequest(
        files=tuple(files),
        inputs=dict(inputs),
        sheets=selection,
        reader=WorkbookReader(
            selection,
            log=log,
            progress=progress,
            first_sheet_only=_first_sheet_only(plugin),
            on_rows=on_rows,
        ),
        options=dict(options),
        log=log,
        progress=progress,
        cancel=token,
        data_dir=plugin.data_dir,
        plugin_dir=plugin.path,
        app_version=app_version,
        ui=_ui_for(plugin, present, token),
    )
    try:
        result = loaded.run(request)
    except AskCancelled:
        return PluginOutcome(frames={}, message="", save_items=())
    return _outcome(result)


def _ui_for(
    plugin: InstalledPlugin, present: Present | None, token: CancelToken
) -> PluginUI:
    manifest = plugin.manifest
    if manifest is None or (manifest.api_version, manifest.api_minor) < SCREENS_API:
        return UnavailableUI('o plugin precisa declarar api_version = "2.3"')
    if present is None:
        return UnavailableUI("esta execução não tem tela")
    return UiBridge(present, token)


def _first_sheet_only(plugin: InstalledPlugin) -> bool:
    """Lê a flag do manifesto; plugin sem manifesto não tem a restrição."""
    manifest = plugin.manifest
    return manifest is not None and manifest.ui.first_sheet_only


def _outcome(result: object) -> PluginOutcome:
    if not isinstance(result, PluginResult):
        raise PluginError(
            "result_invalid",
            f"run() deve devolver PluginResult; recebeu {type(result).__name__}.",
        )
    frames: dict[str, pd.DataFrame] = {}
    for name, frame in result.frames.items():
        if not isinstance(name, str) or not isinstance(frame, pd.DataFrame):
            raise PluginError(
                "result_invalid",
                "frames deve mapear nome de aba para DataFrame.",
            )
        frames[name] = frame
    if not isinstance(result.message, str):
        raise PluginError("result_invalid", "message deve ser texto.")
    items: list[SaveItem] = []
    for item in result.save_items:
        if not isinstance(item, SaveItem):
            raise PluginError("result_invalid", "save_items deve conter SaveItem.")
        items.append(item)
    return PluginOutcome(
        frames=frames,
        message=result.message,
        save_items=tuple(items),
    )


__all__ = ["PluginOutcome", "execute_plugin", "save_items_for"]
