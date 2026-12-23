"""Página desenhada pelo plugin (API 3, ADR 0044): manifesto, loader e tela."""

from __future__ import annotations

from pathlib import Path

import pytest
from plugin_helpers import installed_plugin

from xl_utils.core.plugins.errors import ManifestError
from xl_utils.core.plugins.manifest import parse_manifest
from xl_utils.shared.plugins.install import InstalledPlugin, scan_installed
from xl_utils.shared.plugins.loader import PluginLoader, PluginLoadError

MANIFEST = """\
[plugin]
id = "autor.pagina"
name = "Pagina"
version = "1.0.0"
api_version = 3
entrypoint = "main:run"
description = "Plugin com página."

[ui]
page = "main:page"
"""

RUN = "def run(request):\n    return None\n"
OPTION = '[[options]]\nkey = "k"\nlabel = "L"\ntype = "bool"\n'


def plugin_with(tmp_path: Path, main: str) -> InstalledPlugin:
    return installed_plugin(
        tmp_path,
        plugin_id="autor.pagina",
        manifest=MANIFEST,
        files={"main.py": main},
    )


@pytest.mark.parametrize(
    "manifest",
    [
        MANIFEST.replace("api_version = 3", "api_version = 2"),
        MANIFEST + OPTION,
        MANIFEST.replace('"main:page"', '"page"'),
    ],
)
def test_manifest_refuses_page_out_of_contract(manifest: str) -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest(manifest)

    assert error.value.code == "manifest_invalid"


def test_scan_refuses_page_without_file(tmp_path: Path) -> None:
    path = tmp_path / "autor.pagina"
    (path / "lib").mkdir(parents=True)
    (path / "plugin.toml").write_text(
        MANIFEST.replace("main:page", "tela:page"), encoding="utf-8"
    )
    (path / "lib" / "main.py").write_text(RUN, encoding="utf-8")

    scan = scan_installed(root=tmp_path)

    assert [item.code for item in scan.invalid] == ["page_missing"]


def test_loader_returns_the_page_function(tmp_path: Path) -> None:
    plugin = plugin_with(tmp_path, RUN + "def page(ctx):\n    return ctx\n")
    loader = PluginLoader()

    assert loader.page(plugin)("contexto") == "contexto"
    loader.forget(plugin.id)


@pytest.mark.parametrize(
    ("source", "code"),
    [
        (RUN, "page_missing"),
        (RUN + "page = 1\n", "page_missing"),
        (RUN + "def page():\n    return None\n", "page_signature"),
    ],
)
def test_loader_refuses_a_bad_page(tmp_path: Path, source: str, code: str) -> None:
    plugin = plugin_with(tmp_path, source)
    loader = PluginLoader()

    with pytest.raises(PluginLoadError) as error:
        loader.page(plugin)

    assert error.value.code == code
    loader.forget(plugin.id)
