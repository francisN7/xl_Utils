"""Área “Plugins”: lista, instalação, remoção e execução declarativa."""

from __future__ import annotations

import asyncio
import dataclasses
import json
import os
import re
import shutil
import sys
import threading
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace

import flet as ft
import pandas as pd
import pytest
from loop_page import loop_page, on_loop, wait_for
from plugin_helpers import (
    ASKING_MAIN,
    ASKING_MANIFEST,
    VALID_MANIFEST,
    installed_plugin,
    valid_package,
    write_sidecar,
)

from xl_utils.core.plugins.api_version import API_MINOR, API_VERSION, api_label
from xl_utils.core.plugins.errors import InstallError
from xl_utils.core.plugins.page import PageSpec
from xl_utils.shared.about import PLUGIN_GUIDE_URL
from xl_utils.shared.plugins.install import scan_installed
from xl_utils.shared.plugins.loader import (
    MODULE_PREFIX,
    PluginLoader,
    PluginLoadError,
)
from xl_utils.shared.progress import NullReporter
from xl_utils.ui import responsive, theme
from xl_utils.ui.components import plugin_cards
from xl_utils.ui.pages.plugin_tool import build_plugin_page
from xl_utils.ui.pages.plugins import PluginsPage

OPTIONS_MANIFEST = """\
[plugin]
id = "autor.opcoes"
name = "Opções"
version = "1.0.0"
api_version = 2
entrypoint = "main:run"
description = "Plugin com todos os tipos de opção."

[ui]
multiple_files = true
default_all_sheets = true
note = "Dica da página."

[[options]]
key = "texto"
label = "Texto livre"
type = "text"
default = "oi"

[[options]]
key = "limite"
label = "Limite"
type = "int"
default = 5
min = 1
max = 10

[[options]]
key = "detalhado"
label = "Detalhado"
type = "bool"

[[options]]
key = "modo"
label = "Modo"
type = "choice"
default = "a"
choices = ["a", "b"]
"""

FRAMES = """\
import pandas as pd

from xl_utils.shared.plugins.api import PluginResult


def run(request):
    frame = pd.DataFrame({"aba": sorted(request.sheets.values())[0]})
    return PluginResult(frames={"dados": frame}, message="Tudo certo")
"""

MARKER = """\
from pathlib import Path

Path(__file__).parents[1].joinpath("data", "imported.txt").write_text("x")


def run(request):
    return None
"""


@pytest.fixture(autouse=True)
def clean_synthetic_modules() -> Iterator[None]:
    yield
    for name in [name for name in sys.modules if name.startswith(MODULE_PREFIX)]:
        sys.modules.pop(name, None)


def _texts(control: object) -> list[str]:
    if isinstance(control, ft.Text):
        return [str(control.value)]
    found: list[str] = []
    content = getattr(control, "content", None)
    if content is not None:
        found.extend(_texts(content))
    for child in getattr(control, "controls", None) or []:
        found.extend(_texts(child))
    return found


def _find(control: object, kind: type) -> list[object]:
    found: list[object] = []
    if isinstance(control, kind):
        found.append(control)
    content = getattr(control, "content", None)
    if content is not None:
        found.extend(_find(content, kind))
    for child in getattr(control, "controls", None) or []:
        found.extend(_find(child, kind))
    return found


def test_empty_area_explains_how_to_install(tmp_path: Path) -> None:
    page = PluginsPage(root=tmp_path / "plugins")

    assert page.scan.valid == ()
    assert page.scan.invalid == ()
    assert any("Nenhum plugin instalado" in text for text in _texts(page.control))


def test_install_and_remove_through_the_page(tmp_path: Path) -> None:
    root = tmp_path / "plugins"
    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    page = PluginsPage(root=root)

    info = page.prepare(package)
    assert info.manifest.name == "Plugin de Teste"
    assert page.scan.valid == ()

    plugin = page.install(package)

    assert plugin.id == "autor.teste"
    assert [item.id for item in page.scan.valid] == ["autor.teste"]
    assert any("Plugin de Teste" in text for text in _texts(page.control))

    page.remove("autor.teste")

    assert page.scan.valid == ()
    assert not plugin.path.exists()


def test_install_refuses_duplicate_without_touching_the_first(tmp_path: Path) -> None:
    root = tmp_path / "plugins"
    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    page = PluginsPage(root=root)
    first = page.install(package)

    with pytest.raises(InstallError) as info:
        page.install(package)

    assert info.value.code == "plugin_duplicate"
    assert first.path.is_dir()
    assert [item.id for item in page.scan.valid] == ["autor.teste"]


def test_invalid_folder_is_listed_with_the_code(tmp_path: Path) -> None:
    root = tmp_path / "plugins"
    broken = root / "quebrado"
    broken.mkdir(parents=True)
    (broken / "plugin.toml").write_text("isto não é toml", encoding="utf-8")

    page = PluginsPage(root=root)

    assert [item.path.name for item in page.scan.invalid] == ["quebrado"]
    assert page.scan.invalid[0].code == "manifest_invalid"
    assert any("manifest_invalid" in text for text in _texts(page.control))


def test_api_1_plugin_shows_the_retirement_reason(tmp_path: Path) -> None:
    root = tmp_path / "plugins"
    folder = root / "autor.antigo"
    (folder / "lib").mkdir(parents=True)
    (folder / "lib" / "main.py").write_text("def run(request): ...\n", "utf-8")
    manifest = VALID_MANIFEST.replace('id = "autor.teste"', 'id = "autor.antigo"')
    manifest = manifest.replace("api_version = 2", "api_version = 1")
    (folder / "plugin.toml").write_text(manifest, encoding="utf-8")

    page = PluginsPage(root=root)

    assert page.scan.valid == ()
    assert page.scan.invalid[0].code == "unsupported_api"
    texts = _texts(page.control)
    assert any("unsupported_api" in text and "aposentada" in text for text in texts)


def test_open_asks_the_app_and_builds_the_page_once(tmp_path: Path) -> None:
    plugin = installed_plugin(
        tmp_path,
        plugin_id="autor.opcoes",
        manifest=OPTIONS_MANIFEST,
    )
    opened: list[str] = []
    back: list[bool] = []
    page = PluginsPage(
        root=tmp_path,
        on_open=opened.append,
        on_back=lambda: back.append(True),
    )

    page.open_plugin("autor.opcoes")

    assert opened == ["autor.opcoes"]
    view = page.tool_page("autor.opcoes")
    assert view is not None
    assert page.tool_page("autor.opcoes") is view
    assert page.cached_ids == ("autor.opcoes",)
    assert page.tool_views() == (view,)
    layout = view.data["layout"]
    spec = PageSpec.from_manifest(plugin.manifest)
    texts = _texts(layout.control)
    assert spec.title in texts
    assert "Dica da página." in texts

    fields = _find(layout.control, ft.TextField)
    assert len(fields) == 2
    assert not any(field.label for field in fields)
    dropdowns = _find(layout.control, ft.Dropdown)
    assert not any(item.label for item in dropdowns)
    for label in ("Texto livre", "Limite", "Modo"):
        assert label in texts
    checkboxes = _find(layout.control, ft.Checkbox)
    assert len(checkboxes) == 1
    assert not checkboxes[0].label
    assert "Detalhado" in texts

    voltar = [b for b in _find(view, ft.TextButton) if b.content == "Voltar"]
    assert len(voltar) == 1
    voltar[0].on_click(None)
    assert back == [True]
    assert any("autor.opcoes" in text for text in _texts(page.control))


def test_unknown_plugin_has_no_page_and_does_not_open(tmp_path: Path) -> None:
    opened: list[str] = []
    page = PluginsPage(root=tmp_path, on_open=opened.append)

    page.open_plugin("autor.nada")

    assert opened == []
    assert page.tool_page("autor.nada") is None
    assert any("Plugin não encontrado" in text for text in _texts(page.control))


def test_install_and_remove_notify_and_drop_the_cached_page(tmp_path: Path) -> None:
    root = tmp_path / "plugins"
    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    changes: list[list[str]] = []
    page = PluginsPage(
        root=root,
        on_change=lambda scan: changes.append([item.id for item in scan.valid]),
    )

    page.install(package)
    assert page.tool_page("autor.teste") is not None
    page.remove("autor.teste")

    assert changes == [["autor.teste"], []]
    assert page.cached_ids == ()


def test_browse_and_open_do_not_import_plugin_code(tmp_path: Path) -> None:
    plugin = installed_plugin(tmp_path, files={"main.py": MARKER})
    marker = plugin.data_dir / "imported.txt"
    page = PluginsPage(root=tmp_path)

    page.open_plugin("autor.teste")
    page.tool_page("autor.teste")
    page.read()

    assert not marker.exists()
    assert not [name for name in sys.modules if name.startswith(MODULE_PREFIX)]


def test_execute_uses_frames_and_builds_a_save_item(
    tmp_path: Path,
    xlsx_file: Path,
) -> None:
    plugin = installed_plugin(tmp_path, files={"main.py": FRAMES})
    page = build_plugin_page(plugin, loader=PluginLoader())
    layout = page.data["layout"]
    layout.state.select_files([xlsx_file])
    layout.state.set_sheet_names({xlsx_file: ["Dados"]}, all_sheets=True)
    layout._run_button.disabled = False

    layout.runner._run()

    assert layout.result.kind == "ready"
    assert layout.state.result is not None
    assert list(layout.state.result) == ["dados"]
    assert len(layout.state.save_items) == 1
    assert layout.state.save_items[0].suggested_name.endswith(".xlsx")
    assert "Tudo certo" in " ".join(_texts(layout.result.control))


def test_options_reach_the_plugin_with_the_declared_types(
    tmp_path: Path,
    xlsx_file: Path,
) -> None:
    source = """\
from xl_utils.shared.plugins.api import PluginResult


def run(request):
    options = request.options
    message = "|".join(
        f"{key}={type(options[key]).__name__}:{options[key]}"
        for key in ("texto", "limite", "detalhado", "modo")
    )
    return PluginResult(message=message)
"""
    plugin = installed_plugin(
        tmp_path,
        plugin_id="autor.opcoes",
        manifest=OPTIONS_MANIFEST,
        files={"main.py": source},
    )
    page = build_plugin_page(plugin, loader=PluginLoader())
    layout = page.data["layout"]
    layout.state.select_files([xlsx_file])
    layout.state.set_sheet_names({xlsx_file: ["Dados"]}, all_sheets=True)
    layout._run_button.disabled = False

    texts = _find(layout.control, ft.TextField)
    texts[1].value = "9"
    checkboxes = _find(layout.control, ft.Checkbox)
    checkboxes[0].value = True
    dropdowns = _find(layout.control, ft.Dropdown)
    dropdowns[0].value = "b"

    layout.runner._run()

    assert layout.result.kind == "info"
    assert layout.result.status == "Opções"
    assert "texto=str:oi" in " ".join(_texts(layout.result.control))
    assert "limite=int:9" in " ".join(_texts(layout.result.control))
    assert "detalhado=bool:True" in " ".join(_texts(layout.result.control))
    assert "modo=str:b" in " ".join(_texts(layout.result.control))


def test_long_checkbox_label_wraps_and_toggles_on_click(tmp_path: Path) -> None:
    long_label = "Manter apenas um campo vinculante — AGENDA e FINANCEIRO juntos"[:60]
    manifest = OPTIONS_MANIFEST.replace(
        'label = "Detalhado"', f'label = "{long_label}"'
    )
    plugin = installed_plugin(tmp_path, plugin_id="autor.opcoes", manifest=manifest)
    page = build_plugin_page(plugin, loader=PluginLoader())
    layout = page.data["layout"]

    rows = [
        row
        for row in _find(layout.control, ft.Row)
        if any(isinstance(child, ft.Checkbox) for child in row.controls)
    ]
    assert len(rows) == 1
    checkbox, label = rows[0].controls
    assert isinstance(checkbox, ft.Checkbox)
    assert label.expand
    text = label.content
    assert isinstance(text, ft.Text)
    assert text.value == long_label
    assert text.max_lines is None
    assert text.overflow in (None, ft.TextOverflow.CLIP, ft.TextOverflow.VISIBLE)

    start = bool(checkbox.value)
    label.on_click(None)
    assert checkbox.value is (not start)
    label.on_click(None)
    assert checkbox.value is start


def test_field_labels_sit_above_the_field_and_wrap(tmp_path: Path) -> None:
    plugin = installed_plugin(
        tmp_path, plugin_id="autor.opcoes", manifest=OPTIONS_MANIFEST
    )
    page = build_plugin_page(plugin, loader=PluginLoader())
    layout = page.data["layout"]

    labels: list[str] = []
    for column in _find(layout.control, ft.Column):
        children = column.controls
        if len(children) == 2 and isinstance(children[1], ft.TextField | ft.Dropdown):
            title = children[0]
            assert isinstance(title, ft.Text)
            assert title.max_lines is None
            labels.append(title.value)
    assert labels == ["Texto livre", "Limite", "Modo"]


@pytest.mark.parametrize(
    ("bounds", "accepts_minus"),
    [("min = -5", True), ("min = 0", False), ("min = 1", False), ("", False)],
)
def test_int_field_accepts_minus_only_with_negative_min(
    tmp_path: Path,
    bounds: str,
    accepts_minus: bool,
) -> None:
    manifest = OPTIONS_MANIFEST.replace("min = 1\n", f"{bounds}\n")
    plugin = installed_plugin(tmp_path, plugin_id="autor.opcoes", manifest=manifest)
    page = build_plugin_page(plugin, loader=PluginLoader())

    field = _find(page.data["layout"].control, ft.TextField)[1]
    pattern = field.input_filter.regex_string

    assert re.match(pattern, "12")
    assert bool(re.match(pattern, "-")) is accepts_minus
    assert bool(re.match(pattern, "-3")) is accepts_minus
    assert not re.match(pattern, "3-")
    assert not re.match(pattern, "--3")


@pytest.mark.parametrize(
    ("typed", "kind", "message"),
    [
        ("-3", "info", "limite=-3"),
        ("-6", "error", "mínimo é -5"),
        ("-", "error", "informe um número inteiro"),
    ],
)
def test_negative_int_option_is_validated(
    tmp_path: Path,
    xlsx_file: Path,
    typed: str,
    kind: str,
    message: str,
) -> None:
    plugin = installed_plugin(
        tmp_path,
        plugin_id="autor.opcoes",
        manifest=OPTIONS_MANIFEST.replace("min = 1\n", "min = -5\n"),
        files={
            "main.py": (
                "from xl_utils.shared.plugins.api import PluginResult\n\n\n"
                "def run(request):\n"
                "    limit = request.options['limite']\n"
                "    return PluginResult(message=f'limite={limit}')\n"
            )
        },
    )
    page = build_plugin_page(plugin, loader=PluginLoader())
    layout = page.data["layout"]
    layout.state.select_files([xlsx_file])
    layout.state.set_sheet_names({xlsx_file: ["Dados"]}, all_sheets=True)
    layout._run_button.disabled = False
    _find(layout.control, ft.TextField)[1].value = typed

    layout.runner._run()

    assert layout.result.kind == kind
    assert message in " ".join(_texts(layout.result.control))


def test_invalid_option_stops_before_the_plugin(
    tmp_path: Path,
    xlsx_file: Path,
) -> None:
    plugin = installed_plugin(
        tmp_path,
        plugin_id="autor.opcoes",
        manifest=OPTIONS_MANIFEST,
        files={
            "main.py": (
                "from xl_utils.shared.plugins.api import PluginResult\n\n\n"
                "def run(request):\n"
                "    return PluginResult(message='executou')\n"
            )
        },
    )
    loader = PluginLoader()
    page = build_plugin_page(plugin, loader=loader)
    layout = page.data["layout"]
    layout.state.select_files([xlsx_file])
    layout.state.set_sheet_names({xlsx_file: ["Dados"]}, all_sheets=True)
    layout._run_button.disabled = False
    fields = _find(layout.control, ft.TextField)
    fields[1].value = "0"

    layout.runner._run()

    assert loader.loaded_ids() == ()
    assert layout.result.kind == "error"
    assert layout.result.status == "Confira a seleção"
    assert "mínimo é 1" in " ".join(_texts(layout.result.control))


def test_broken_plugin_isolates_the_import_error(
    tmp_path: Path,
    xlsx_file: Path,
) -> None:
    plugin = installed_plugin(
        tmp_path,
        files={"main.py": "raise RuntimeError('import quebrado')\n"},
    )
    page = build_plugin_page(plugin, loader=PluginLoader())
    layout = page.data["layout"]
    layout.state.select_files([xlsx_file])
    layout.state.set_sheet_names({xlsx_file: ["Dados"]}, all_sheets=True)
    layout._run_button.disabled = False

    layout.runner._run()

    assert layout.result.kind == "error"
    assert "falha ao importar main:run" in layout.result.diagnostics
    assert "import quebrado" in layout.result.diagnostics
    assert not [name for name in sys.modules if name.startswith(MODULE_PREFIX)]


def test_unreadable_plugin_title_keeps_clear_of_the_top_menu(
    tmp_path: Path,
) -> None:
    plugin = dataclasses.replace(installed_plugin(tmp_path), manifest=None)
    page = build_plugin_page(plugin, loader=PluginLoader())

    column = page.content
    assert isinstance(column, ft.Column)
    header = column.controls[0]
    assert isinstance(header, ft.Container)
    assert header.content.value == plugin.name
    assert header.padding.right == theme.TOP_MENU_RESERVE


def test_remove_drops_the_loaded_module(tmp_path: Path) -> None:
    plugin = installed_plugin(tmp_path, files={"main.py": FRAMES})
    loader = PluginLoader()
    page = PluginsPage(root=tmp_path, loader=loader)
    page.tool_page(plugin.id)
    loader.load(plugin)

    page.remove(plugin.id)

    assert loader.loaded_ids() == ()
    assert not [name for name in sys.modules if name.startswith(MODULE_PREFIX)]
    assert page.cached_ids == ()


def test_registry_has_a_single_plugins_entrance() -> None:
    from xl_utils.ui.pages.registry import FOOTER_PAGES, PAGES, TOOLS

    entries = [tool for tool in PAGES if tool.id == "plugins"]

    assert len(entries) == 1
    assert entries[0].label == "Plugins"
    assert entries[0] in FOOTER_PAGES
    assert all(tool.id != "plugins" for tool in TOOLS)


def test_scan_does_not_run_plugin_code(tmp_path: Path) -> None:
    installed_plugin(tmp_path, files={"main.py": MARKER})

    result = scan_installed(root=tmp_path)

    assert [item.id for item in result.valid] == ["autor.teste"]
    assert not (tmp_path / "autor.teste" / "data" / "imported.txt").exists()


SLOTS_MANIFEST = """\
[plugin]
id = "autor.slots"
name = "Slots"
version = "1.0.0"
api_version = {api}
entrypoint = "main:run"
description = "Plugin com entradas nomeadas."

[ui]
{flag}
[[ui.inputs]]
key = "agenda"
label = "AGENDA"
"""

SHEETS_ECHO = """\
from xl_utils.shared.plugins.api import PluginResult


def run(request):
    path = request.inputs["agenda"]
    picked = ",".join(request.sheets[path])
    read = ",".join(request.reader.read(path, all_sheets=True))
    return PluginResult(message=f"sheets={picked}|read={read}")
"""


def _two_sheets(tmp_path: Path) -> Path:
    path = tmp_path / "agenda.xlsx"
    with pd.ExcelWriter(path) as writer:
        for name in ("Primeira", "Segunda"):
            pd.DataFrame({"x": [name]}).to_excel(writer, sheet_name=name, index=False)
    return path


def _slots_page(tmp_path: Path, *, flag: bool) -> object:
    manifest = SLOTS_MANIFEST.format(
        api='"2.1"' if flag else "2",
        flag="first_sheet_only = true\n" if flag else "",
    )
    plugin = installed_plugin(
        tmp_path / "plugins",
        plugin_id="autor.slots",
        manifest=manifest,
        files={"main.py": SHEETS_ECHO},
    )
    return build_plugin_page(plugin, loader=PluginLoader()).data["layout"]


def _contains(root: object, target: object) -> bool:
    return any(found is target for found in _find(root, type(target)))


def test_named_inputs_show_the_sheet_chips(tmp_path: Path) -> None:
    layout = _slots_page(tmp_path, flag=False)
    path = _two_sheets(tmp_path)

    layout.inputs._labeled_changed("AGENDA", [path])

    assert _contains(layout.control, layout.sheet_selector.control)
    assert layout.state.selected_sheets == {path: {"Primeira", "Segunda"}}
    assert "AGENDA · agenda.xlsx · 2 aba(s)" in _texts(layout.sheet_selector.control)

    layout.sheet_selector._toggle(path, "Primeira")
    layout.runner._run()

    message = " ".join(_texts(layout.result.control))
    assert "sheets=Segunda" in message
    assert "read=Primeira,Segunda" in message


def test_first_sheet_only_hides_the_chips_and_reads_one_sheet(
    tmp_path: Path,
) -> None:
    layout = _slots_page(tmp_path, flag=True)
    path = _two_sheets(tmp_path)

    layout.inputs._labeled_changed("AGENDA", [path])

    assert not _contains(layout.control, layout.sheet_selector.control)
    assert layout.state.selected_sheets == {path: {"Primeira"}}

    layout.runner._run()

    message = " ".join(_texts(layout.result.control))
    assert "sheets=Primeira" in message
    assert "read=Primeira" in message
    assert "Segunda" not in message


def test_install_and_remove_touch_the_screen_only_on_the_loop(tmp_path: Path) -> None:
    """S41a (E1-1): só o disco vai para a thread; lista e aviso ao app no loop."""
    import asyncio
    import threading

    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    threads: list[threading.Thread] = []
    page = PluginsPage(
        root=tmp_path / "plugins",
        on_change=lambda _scan: threads.append(threading.current_thread()),
    )

    async def flow() -> threading.Thread:
        await page._install_async(package)
        plugin = page.scan.valid[0]
        await page._remove_async(plugin.id, plugin.name)
        return threading.current_thread()

    loop_thread = asyncio.run(flow())

    assert page.scan.valid == ()
    assert threads == [loop_thread, loop_thread]


def test_plugin_asks_on_screen_and_receives_the_answer(
    tmp_path: Path,
    xlsx_file: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plugin = installed_plugin(
        tmp_path,
        plugin_id="autor.pergunta",
        manifest=ASKING_MANIFEST,
        files={"main.py": ASKING_MAIN},
    )
    page = build_plugin_page(plugin, loader=PluginLoader())
    layout, questions = page.data["layout"], page.data["questions"]
    layout.state.select_files([xlsx_file])
    layout.state.set_sheet_names({xlsx_file: ["Dados"]}, all_sheets=True)

    with loop_page() as fake:
        monkeypatch.setattr(layout, "_page", lambda: fake)
        layout.runner._begin([])
        run = threading.Thread(
            target=layout.runner._execute, args=(NullReporter(),), daemon=True
        )
        run.start()
        wait_for(lambda: questions.step)
        assert questions.rows
        on_loop(fake, lambda: setattr(questions.area.view.control, "value", "Ana"))
        on_loop(fake, questions._continue_clicked)
        run.join(2)
        assert not run.is_alive()

    assert layout.result.kind == "ready"
    assert layout.state.result["r"]["nome"].tolist() == ["Ana"]


def test_page_of_a_plugin_that_vanished_is_aborted_on_read(tmp_path: Path) -> None:
    plugin = installed_plugin(tmp_path)
    area = PluginsPage(root=tmp_path)
    page = area.tool_page(plugin.id)
    assert page is not None
    shutil.rmtree(plugin.path)

    area.read()

    assert area.open_page(plugin.id) is None


@pytest.mark.parametrize(
    ("version", "title", "verb", "warning"),
    [
        ("2.0.0", "Atualizar Plugin de Teste?", "Atualizar", ""),
        ("1.0.0", "Reinstalar Plugin de Teste?", "Reinstalar", "já está instalada"),
        (
            "0.9.0",
            "Voltar a versão de Plugin de Teste?",
            "Voltar para a 0.9.0",
            "⚠ A versão 0.9.0 é mais antiga",
        ),
    ],
)
def test_update_dialog_three_cases(
    tmp_path: Path, version: str, title: str, verb: str, warning: str
) -> None:
    installed = installed_plugin(tmp_path / "plugins")
    package = valid_package(
        tmp_path / "plugin.tar.xz",
        manifest=VALID_MANIFEST.replace('"1.0.0"', f'"{version}"'),
    )
    write_sidecar(package)
    info = PluginsPage(root=tmp_path / "plugins").prepare(package)

    dialog = plugin_cards.update_dialog(
        installed, info, width=400, on_confirm=lambda: None, on_cancel=lambda: None
    )

    texts = _texts(dialog.content)
    assert _texts(dialog.title) == [title]
    assert isinstance(dialog.actions[1], ft.FilledButton)
    assert dialog.actions[1].content == verb
    assert any("(data/) são mantidos" in text for text in texts)
    assert version in texts
    if warning:
        assert any(warning in text for text in texts)
    else:
        assert not any("⚠" in text for text in texts)


def test_rollback_dialog_keeps_a_long_plugin_name_whole(tmp_path: Path) -> None:
    name = "Conferência Mensal de Honorários e Custas Processuais dos " + "x" * 22
    manifest = VALID_MANIFEST.replace('"Plugin de Teste"', f'"{name}"')
    installed = installed_plugin(tmp_path / "plugins", manifest=manifest)
    package = valid_package(
        tmp_path / "plugin.tar.xz",
        manifest=manifest.replace('"1.0.0"', '"0.9.0"'),
    )
    write_sidecar(package)
    info = PluginsPage(root=tmp_path / "plugins").prepare(package)

    dialog = plugin_cards.update_dialog(
        installed, info, width=295, on_confirm=lambda: None, on_cancel=lambda: None
    )

    assert len(name) == 80
    assert _texts(dialog.title) == [f"Voltar a versão de {name}?"]
    assert isinstance(dialog.title, ft.Text)
    assert dialog.title.max_lines is None


def _update_screen(
    tmp_path: Path,
) -> tuple[PluginsPage, _DialogPage, Path]:
    root = tmp_path / "plugins"
    installed = installed_plugin(root)
    (installed.data_dir / "regras.txt").write_text("minhas", encoding="utf-8")
    package = valid_package(
        tmp_path / "plugin.tar.xz",
        manifest=VALID_MANIFEST.replace('"1.0.0"', '"2.0.0"'),
    )
    write_sidecar(package)
    plugins = PluginsPage(root=root)
    fake = _DialogPage()
    plugins._page = lambda: fake  # type: ignore[method-assign]
    return plugins, fake, package


def _confirm(dialog: ft.AlertDialog) -> None:
    button = next(a for a in dialog.actions if isinstance(a, ft.FilledButton))
    button.on_click(None)  # type: ignore[misc]


def test_update_keeps_data_and_forgets_the_old_code(tmp_path: Path) -> None:
    plugins, fake, package = _update_screen(tmp_path)
    old_view = plugins.tool_page("autor.teste")
    forgotten: list[str] = []
    plugins._loader.forget = forgotten.append  # type: ignore[method-assign]

    plugins._confirm(package, plugins.prepare(package))
    assert fake.dialogs[-1].title.value == "Atualizar Plugin de Teste?"  # type: ignore[union-attr]
    _confirm(fake.dialogs[-1])

    assert plugins.tool_page("autor.teste") is None, "não abre durante a troca"
    assert old_view is not None and old_view.disabled
    fake.run()

    plugin = plugins.scan.valid[0]
    assert plugin.version == "2.0.0"
    assert (plugin.data_dir / "regras.txt").read_text(encoding="utf-8") == "minhas"
    assert forgotten == ["autor.teste"]
    assert plugins.tool_page("autor.teste") is not old_view


def test_failed_update_gives_the_old_page_back(tmp_path: Path) -> None:
    plugins, fake, package = _update_screen(tmp_path)
    old_view = plugins.tool_page("autor.teste")
    plugins._confirm(package, plugins.prepare(package))
    _confirm(fake.dialogs[-1])
    package.unlink()

    fake.run()

    assert plugins.tool_page("autor.teste") is old_view
    assert old_view is not None and not old_view.disabled
    assert str(plugins._notice.value).startswith("Não foi possível instalar")


@pytest.mark.parametrize("reason", ["run", "save", "pick"])
@pytest.mark.parametrize("when", ["before", "after"])
def test_busy_plugin_is_not_updated(tmp_path: Path, reason: str, when: str) -> None:
    plugins, fake, package = _update_screen(tmp_path)
    view = plugins.tool_page("autor.teste")
    assert view is not None
    info = plugins.prepare(package)
    if when == "before":
        view.data["layout"].busy.reason = reason

    plugins._confirm(package, info)
    if when == "after":
        view.data["layout"].busy.reason = reason
        _confirm(fake.dialogs[-1])

    assert not fake.tasks
    assert not fake.dialogs
    assert plugins._notice.value == (
        "Plugin de Teste está em uso. Espere terminar e tente de novo."
    )
    assert scan_installed(root=tmp_path / "plugins").valid[0].version == "1.0.0"


class _DialogPage:
    def __init__(self) -> None:
        self.width: float | None = None
        self.dialogs: list[ft.AlertDialog] = []
        self.tasks: list[tuple[Callable, tuple]] = []

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.dialogs.append(dialog)

    def pop_dialog(self) -> None:
        self.dialogs.pop()

    def run_task(self, handler: Callable, *args: object) -> None:
        self.tasks.append((handler, args))

    def run(self) -> None:
        handler, args = self.tasks.pop()
        asyncio.run(handler(*args))


def _buttons(control: object, tooltip: str) -> list[ft.IconButton]:
    found = []
    for button in _find(control, ft.IconButton):
        assert isinstance(button, ft.IconButton)
        if button.tooltip == tooltip:
            found.append(button)
    return found


def _broken(root: Path, plugin_id: str = "autor.teste", *, data: bool = True) -> Path:
    folder = root / plugin_id
    (folder / "data").mkdir(parents=True)
    (folder / "plugin.toml").write_text("isto não é toml [", encoding="utf-8")
    if data:
        (folder / "data" / "regras.txt").write_text("minhas", encoding="utf-8")
    return folder


def _dialog_screen(tmp_path: Path, **kwargs) -> tuple[PluginsPage, _DialogPage]:
    plugins = PluginsPage(
        root=tmp_path / "plugins", backups_root=tmp_path / "backups", **kwargs
    )
    fake = _DialogPage()
    plugins._page = lambda: fake  # type: ignore[method-assign]
    return plugins, fake


def test_header_shows_the_api_version_of_the_code(tmp_path: Path) -> None:
    opened: list[str] = []
    plugins, _fake = _dialog_screen(
        tmp_path, opener=lambda url: opened.append(url) is None
    )

    expected = f"API de plugins {api_label(API_VERSION, API_MINOR)}"
    assert expected in _texts(plugins.control)

    plugins._open_guide()

    assert opened == [PLUGIN_GUIDE_URL]
    assert not plugins._notice.value


def test_guide_that_does_not_open_shows_the_address(tmp_path: Path) -> None:
    plugins, _fake = _dialog_screen(tmp_path, opener=lambda _url: False)

    plugins._open_guide()

    message = str(plugins._notice.value)
    assert PLUGIN_GUIDE_URL.removeprefix("https://") in message
    assert "https://" not in message


@pytest.mark.parametrize("broken", [False, True])
def test_save_data_from_the_card(tmp_path: Path, broken: bool) -> None:
    root = tmp_path / "plugins"
    if broken:
        folder = _broken(root)
    else:
        installed = installed_plugin(root)
        (installed.data_dir / "regras.txt").write_text("minhas", encoding="utf-8")
        folder = installed.path
    plugins, fake = _dialog_screen(tmp_path)
    button = _buttons(plugins.control, "Salvar cópia dos dados")[0]

    button.on_click(None)  # type: ignore[misc]
    assert "Salvando os dados…" in _texts(plugins.control)
    assert plugins._busy
    assert plugins.is_swapping("autor.teste") is not broken
    fake.run()

    saved = next((tmp_path / "backups").iterdir())
    assert (saved / "data" / "regras.txt").read_text(encoding="utf-8") == "minhas"
    assert (folder / "data" / "regras.txt").is_file()
    assert any(str(saved) in text for text in _texts(plugins.control))
    assert not plugins._busy
    assert not plugins.is_swapping("autor.teste")


def test_failed_save_is_explained_in_the_card(tmp_path: Path, monkeypatch) -> None:
    _broken(tmp_path / "plugins")
    plugins, fake = _dialog_screen(tmp_path)

    def refuse(*_args, **_kwargs):
        raise InstallError("no_space", "Espaço insuficiente.")

    monkeypatch.setattr("xl_utils.ui.pages.plugins.save_data", refuse)
    _buttons(plugins.control, "Salvar cópia dos dados")[0].on_click(None)  # type: ignore[misc]
    fake.run()

    expected = (
        "Não foi possível salvar os dados: Espaço insuficiente. Nada foi alterado."
    )
    assert expected in _texts(plugins.control)


def test_plugin_without_data_has_the_button_off(tmp_path: Path) -> None:
    installed_plugin(tmp_path / "plugins")
    plugins, _fake = _dialog_screen(tmp_path)

    assert _buttons(plugins.control, "Este plugin não tem dados")[0].disabled


def test_broken_plugin_can_be_removed_from_the_card(tmp_path: Path) -> None:
    folder = _broken(tmp_path / "plugins")
    plugins, fake = _dialog_screen(tmp_path)
    assert (
        "Para trocar, use “Instalar plugin” com o pacote novo. "
        "Salve os dados antes de remover."
    ) in _texts(plugins.control)

    _buttons(plugins.control, "Remover plugin")[0].on_click(None)  # type: ignore[misc]
    _confirm(fake.dialogs[-1])
    fake.run()

    assert not folder.exists()


def test_folder_with_a_name_that_is_not_an_id_has_no_remove(tmp_path: Path) -> None:
    _broken(tmp_path / "plugins", "Pasta Ruim")
    plugins, _fake = _dialog_screen(tmp_path)

    assert not _buttons(plugins.control, "Remover plugin")


def _replace_screen(
    tmp_path: Path, *, data: bool = True, recorded: str | None = None
) -> tuple[PluginsPage, _DialogPage, Path]:
    folder = _broken(tmp_path / "plugins", data=data)
    if recorded is not None:
        record = json.dumps({"version": recorded})
        (folder / "install.json").write_text(record, encoding="utf-8")
    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    plugins, fake = _dialog_screen(tmp_path)
    plugins._confirm(package, plugins.prepare(package))
    return plugins, fake, folder


KEPT = "Os dados que o plugin guardou (data/) são mantidos."


@pytest.mark.parametrize("data", [True, False])
def test_broken_plugin_is_replaced_from_the_dialog(tmp_path: Path, data: bool) -> None:
    plugins, fake, folder = _replace_screen(tmp_path, data=data)
    dialog = fake.dialogs[-1]
    shown = _texts(dialog.content)
    assert dialog.title.value == "Substituir o plugin com erro?"  # type: ignore[union-attr]
    assert "O plugin instalado não abre:" in shown
    assert any(text.startswith("manifest_invalid · ") for text in shown)
    assert (KEPT in shown) is data

    _confirm(dialog)
    assert plugins._busy
    fake.run()

    assert [item.id for item in plugins.scan.valid] == ["autor.teste"]
    assert (folder / "data" / "regras.txt").is_file() is data
    done = "Plugin de Teste 1.0.0 instalado no lugar da versão com erro."
    if data:
        done += " Os dados foram mantidos."
    assert plugins._notice.value == done
    assert not plugins._busy
    assert not (tmp_path / "backups").exists()


@pytest.mark.parametrize(
    ("recorded", "older"),
    [("2.0.0", True), ("1.0.0", False), ("0.9.0", False), ("torta", False)],
)
def test_replace_dialog_shows_the_recorded_version(
    tmp_path: Path, recorded: str, older: bool
) -> None:
    _plugins, fake, _folder = _replace_screen(tmp_path, recorded=recorded)

    shown = _texts(fake.dialogs[-1].content)

    known = recorded != "torta"
    assert (f"O plugin instalado (versão {recorded}) não abre:" in shown) is known
    assert any("é mais antiga que a instalada" in text for text in shown) is older


def test_cancelled_replace_changes_nothing(tmp_path: Path) -> None:
    plugins, fake, folder = _replace_screen(tmp_path)
    before = (folder / "plugin.toml").read_bytes()

    fake.dialogs[-1].actions[0].on_click(None)  # type: ignore[union-attr, misc]

    assert not fake.dialogs
    assert not fake.tasks
    assert not plugins._busy
    assert (folder / "plugin.toml").read_bytes() == before


def test_double_click_replaces_once(tmp_path: Path) -> None:
    _plugins, fake, _folder = _replace_screen(tmp_path)
    dialog = fake.dialogs[-1]

    _confirm(dialog)
    _confirm(dialog)

    assert len(fake.tasks) == 1


def test_failed_replace_keeps_the_broken_folder(tmp_path: Path, monkeypatch) -> None:
    plugins, fake, folder = _replace_screen(tmp_path)

    def refuse(*_args, **_kwargs):
        raise InstallError("no_space", "Espaço insuficiente.")

    monkeypatch.setattr("xl_utils.ui.pages.plugins.install_package", refuse)
    _confirm(fake.dialogs[-1])
    fake.run()

    assert "no_space: Espaço insuficiente." in str(plugins._notice.value)
    assert (folder / "data" / "regras.txt").is_file()
    assert not plugins._busy


@pytest.mark.skipif(os.name == "nt", reason="symlink exige privilégio no Windows")
def test_broken_linked_plugin_is_not_replaced(tmp_path: Path) -> None:
    real = _broken(tmp_path / "fora")
    (tmp_path / "plugins").mkdir()
    (tmp_path / "plugins" / "autor.teste").symlink_to(real, target_is_directory=True)
    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    plugins, fake = _dialog_screen(tmp_path)

    plugins._confirm(package, plugins.prepare(package))

    dialog = fake.dialogs[-1]
    assert dialog.title.value == "Não dá para atualizar"  # type: ignore[union-attr]
    assert not any(isinstance(a, ft.FilledButton) for a in dialog.actions)
    assert (real / "data" / "regras.txt").is_file()


def test_broken_found_while_installing_asks_before_replacing(tmp_path: Path) -> None:
    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    plugins, fake = _dialog_screen(tmp_path)
    info = plugins.prepare(package)
    # A pasta quebrada aparece depois da confirmação.
    folder = _broken(tmp_path / "plugins")

    asyncio.run(plugins._install_async(package, info=info))

    title = fake.dialogs[-1].title.value  # type: ignore[union-attr]
    assert title == "Substituir o plugin com erro?"
    assert not fake.tasks
    assert (folder / "plugin.toml").read_text(encoding="utf-8") == "isto não é toml ["
    assert "plugin_duplicate" not in str(plugins._notice.value)


def test_plugin_broken_while_running_is_not_replaced(
    tmp_path: Path, monkeypatch
) -> None:
    installed = installed_plugin(tmp_path / "plugins")
    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    plugins, fake = _dialog_screen(tmp_path)
    info = plugins.prepare(package)
    monkeypatch.setattr("xl_utils.ui.pages.plugins.tool_busy", lambda _view: True)
    (installed.path / "plugin.toml").unlink()

    plugins._confirm(package, info)

    assert not fake.dialogs
    assert "está em uso" in str(plugins._notice.value)


def test_save_waits_while_the_plugin_is_in_use(tmp_path: Path, monkeypatch) -> None:
    installed = installed_plugin(tmp_path / "plugins")
    (installed.data_dir / "regras.txt").write_text("minhas", encoding="utf-8")
    plugins, fake = _dialog_screen(tmp_path)
    monkeypatch.setattr("xl_utils.ui.pages.plugins.tool_busy", lambda _view: True)

    plugins._save_plugin_clicked(installed)

    assert not fake.tasks
    assert "está em uso" in str(plugins._notice.value)


def test_folder_removed_outside_the_app_no_longer_blocks(tmp_path: Path) -> None:
    folder = _broken(tmp_path / "plugins")
    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    plugins, fake = _dialog_screen(tmp_path)
    shutil.rmtree(folder)

    plugins._confirm(package, plugins.prepare(package))

    assert fake.dialogs[-1].title.value == "Instalar plugin?"  # type: ignore[union-attr]


@pytest.mark.parametrize(
    ("name", "code"),
    [("ReviewScreen", "api_removed"), ("NaoExiste", "plugin_import_failed")],
)
def test_import_of_a_removed_screen_explains_the_update(
    tmp_path: Path,
    xlsx_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    code: str,
) -> None:
    source = (
        f"from xl_utils.shared.plugins.api import {name}\n\n\n"
        "def run(request):\n    return None\n"
    )
    plugin = installed_plugin(tmp_path, files={"main.py": source})
    with pytest.raises(PluginLoadError) as error:
        PluginLoader().load(plugin)
    assert error.value.code == code

    page = build_plugin_page(plugin, loader=PluginLoader())
    layout = page.data["layout"]
    layout.state.select_files([xlsx_file])
    layout.state.set_sheet_names({xlsx_file: ["Dados"]}, all_sheets=True)
    with loop_page() as fake:
        monkeypatch.setattr(layout, "_page", lambda: fake)
        layout.runner._begin([])
        run = threading.Thread(
            target=layout.runner._execute, args=(NullReporter(),), daemon=True
        )
        run.start()
        run.join(2)
        assert not run.is_alive()

    assert layout.result.kind == "error"
    outdated = str(layout.result.status) == "Este plugin precisa ser atualizado"
    assert outdated is (code == "api_removed")


def test_error_notice_scrolls_back_into_view(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """S69: a coluna inteira rola; o aviso no topo precisa voltar à vista."""
    page = PluginsPage(root=tmp_path / "plugins")
    tasks: list = []
    fake = SimpleNamespace(run_task=lambda _handler, *args: tasks.append(args))
    monkeypatch.setattr(page, "_page", lambda: fake)

    page._fail_text("falhou")
    assert tasks == []

    page._follow_scroll(SimpleNamespace(pixels=300))
    page._fail_text("falhou")
    assert tasks == [(0,)]


def test_header_buttons_go_below_the_text_under_981(tmp_path: Path) -> None:
    page = PluginsPage(root=tmp_path / "plugins")
    header = page.control.content.controls[0].content.controls[0]
    text, *buttons = header.controls

    for width in (980, 801):
        responsive.set_width(width)
        assert header.wrap and text.width == responsive.FULL_WIDTH
        assert [item.width for item in buttons] == [None] * 2

    responsive.set_width(981)
    assert not header.wrap and (text.expand, text.width) == (True, None)


def test_header_and_cards_stack_below_801(tmp_path: Path) -> None:
    root = tmp_path / "plugins"
    (root / "quebrado").mkdir(parents=True)
    page = PluginsPage(root=root)
    column = page.control.content.controls[0].content
    header = column.controls[0]
    text, *buttons = header.controls

    responsive.set_width(800)
    assert header.wrap and text.expand is None
    assert [item.width for item in (text, *buttons)] == [responsive.FULL_WIDTH] * 3

    # Cartão redesenhado na janela estreita já nasce empilhado.
    page.refresh_data()
    assert page._list.controls[0].content.controls[0].wrap

    responsive.set_width(1200)
    assert not header.wrap and text.expand is True
    assert [item.width for item in (text, *buttons)] == [None] * 3
