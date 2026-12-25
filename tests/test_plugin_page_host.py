"""Página desenhada pelo plugin (API 3, ADR 0044): manifesto, loader e tela."""

from __future__ import annotations

import sys
import threading
from collections.abc import Callable, Iterator
from pathlib import Path

import flet as ft
import pytest
from loop_page import loop_page, on_loop, wait_for
from plugin_helpers import installed_plugin

from xl_utils.core.plugins.errors import ManifestError
from xl_utils.core.plugins.manifest import parse_manifest
from xl_utils.core.plugins.package import build_package
from xl_utils.shared.plugins.install import InstalledPlugin, scan_installed
from xl_utils.shared.plugins.loader import (
    MODULE_PREFIX,
    PluginLoader,
    PluginLoadError,
)
from xl_utils.shared.progress import ProgressEvent
from xl_utils.ui.components.plugin_page import PluginPage
from xl_utils.ui.components.tool_layout import ToolLayout
from xl_utils.ui.pages.plugin_tool import (
    build_plugin_page,
    plugin_page_of,
    questions_of,
)
from xl_utils.ui.pages.plugins import PluginsPage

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


# --- a página na tela ------------------------------------------------------

SECRET = "CELULA-SECRETA"

SPLIT_PAGE = """\
import flet as ft
import pandas as pd

from xl_utils.shared.plugins.api import PageView, PluginResult

SEEN = []
LABEL = ft.Text("vazio")


def run(request):
    return PluginResult(frames={"r": pd.DataFrame(dict(request.options), index=[0])})


def page(ctx):
    def changed():
        SEEN.append((dict(ctx.inputs), ctx.files))
        LABEL.value = ",".join(sorted(ctx.inputs))

    body = ctx.split([ctx.card("1. Entrada", ctx.attachments), LABEL], ctx.result)
    return PageView(body, lambda: {"modo": "a"}, changed)
"""

PLAIN_PAGE = """\
import flet as ft

from xl_utils.shared.plugins.api import PageView


def run(request):
    return None


def page(ctx):
    hidden = ft.Column([ctx.attachments, ctx.result], visible=False)
    return PageView(ft.Column([ft.Text("corpo"), hidden]), dict)
"""

SLOTS = """
[[ui.inputs]]
key = "origem"
label = "Origem"
"""


@pytest.fixture
def build(tmp_path: Path) -> Iterator[Callable[..., ft.Control]]:
    loader = PluginLoader()

    def make(source: str) -> ft.Control:
        plugin = installed_plugin(
            tmp_path,
            plugin_id="autor.pagina",
            manifest=MANIFEST + SLOTS,
            files={"main.py": source},
        )
        view = build_plugin_page(plugin, loader=loader)
        page = plugin_page_of(view)
        assert page is not None
        page.show()
        return view

    yield make
    loader.forget()


def texts(control: object) -> list[str]:
    """Todo texto da árvore, visível ou não."""
    found: list[str] = []
    if isinstance(control, ft.Text):
        found.append(str(control.value))
    for name in ("content", "controls"):
        child = getattr(control, name, None)
        for item in child if isinstance(child, list) else [child]:
            if isinstance(item, ft.Control):
                found.extend(texts(item))
    return found


def parts(view: ft.Control) -> tuple[ToolLayout, PluginPage]:
    page = plugin_page_of(view)
    assert page is not None
    return page.layout, page


def assert_broken(view: ft.Control, kind: str) -> None:
    layout, page = parts(view)
    shown = " ".join(texts(page.body))
    assert f"O erro foi do tipo {kind}." in shown
    assert layout.blocked
    assert layout._run_button.disabled
    assert layout.badge.text == "Com erro"
    everything = shown + layout.result.log.text + layout.result.diagnostics
    assert SECRET not in everything


def attach(view: ft.Control, path: Path) -> None:
    layout, _ = parts(view)
    layout.inputs._labeled_changed("Origem", [path])


def test_split_page_runs_with_what_read_returns(
    build: Callable[..., ft.Control], xlsx_file: Path
) -> None:
    view = build(SPLIT_PAGE)
    layout, page = parts(view)

    attach(view, xlsx_file)
    layout.runner._run()

    assert "origem" in texts(page.body)
    assert layout.state.result["r"].to_dict("records") == [{"modo": "a"}]
    assert layout.state.options == {}


def test_changed_sees_attachment_and_sheet_selection(
    build: Callable[..., ft.Control], xlsx_file: Path
) -> None:
    view = build(SPLIT_PAGE)
    layout, _ = parts(view)
    seen = sys.modules[layout_module()].SEEN

    attach(view, xlsx_file)
    after_attach = len(seen)
    layout.inputs._selection_changed(layout.state.selected_sheets)

    assert seen[-1] == ({"origem": xlsx_file}, (xlsx_file,))
    assert len(seen) == after_attach + 1


def layout_module() -> str:
    return next(
        name
        for name in sys.modules
        if name.startswith(f"{MODULE_PREFIX}autor_pagina_") and name.endswith(".main")
    )


def test_page_without_split_mounts(build: Callable[..., ft.Control]) -> None:
    layout, page = parts(build(PLAIN_PAGE))

    assert "corpo" in texts(page.body)
    assert not layout.blocked


PAGE_HEAD = """\
import flet as ft

from xl_utils.shared.plugins.api import PageView


def run(request):
    return None


def page(ctx):
    both = ft.Column([ctx.attachments, ctx.result])
"""


@pytest.mark.parametrize(
    ("source", "kind"),
    [
        (f"raise KeyError('{SECRET}')\n", "KeyError"),
        (PAGE_HEAD + f"    raise KeyError('{SECRET}')\n", "KeyError"),
        (PAGE_HEAD + "    return both\n", "PageContractError"),
        (PAGE_HEAD + "    return PageView('texto', dict)\n", "PageContractError"),
        (RUN, "PluginLoadError"),
        (
            PAGE_HEAD.replace("ft.Column([ctx.attachments, ctx.result])", "ft.Text()")
            + "    return PageView(both, dict)\n",
            "PageContractError",
        ),
    ],
)
def test_broken_page_shows_only_the_type(
    build: Callable[..., ft.Control], source: str, kind: str
) -> None:
    assert_broken(build(source), kind)


def test_invalid_control_fails_on_update(
    build: Callable[..., ft.Control], monkeypatch: pytest.MonkeyPatch
) -> None:
    def send(_self: PluginPage) -> None:
        raise ValueError(SECRET)

    monkeypatch.setattr(PluginPage, "_send", send)

    assert_broken(build(PLAIN_PAGE), "ValueError")


def test_changed_failure_breaks_the_page(
    build: Callable[..., ft.Control], xlsx_file: Path
) -> None:
    source = PAGE_HEAD + (
        "    def changed():\n"
        f"        raise KeyError('{SECRET}')\n"
        "    return PageView(both, dict, changed)\n"
    )
    view = build(source)

    attach(view, xlsx_file)

    assert_broken(view, "KeyError")
    layout, _ = parts(view)
    layout.runner._run()
    assert not layout.state.result


@pytest.mark.parametrize(
    ("read", "kind"),
    [(f"raise KeyError('{SECRET}')", "KeyError"), ("return [1]", "TypeError")],
)
def test_read_failure_shows_only_the_type(
    build: Callable[..., ft.Control], xlsx_file: Path, read: str, kind: str
) -> None:
    view = build(
        PAGE_HEAD + f"    def read():\n        {read}\n"
        "    return PageView(both, read)\n"
    )
    layout, _ = parts(view)
    attach(view, xlsx_file)

    layout.runner._run()

    assert layout.result.status == "A página do plugin Pagina falhou."
    assert kind in str(layout.state.error)
    assert not layout.state.result
    assert SECRET not in layout.result.log.text + layout.result.diagnostics


def test_read_refusal_shows_the_message(
    build: Callable[..., ft.Control], xlsx_file: Path
) -> None:
    view = build(
        PAGE_HEAD + "    def read():\n"
        "        raise ValueError('Marque uma coluna.')\n"
        "    return PageView(both, read)\n"
    )
    layout, _ = parts(view)
    attach(view, xlsx_file)

    layout.runner._run()

    assert layout.result.status == "Confira a seleção"
    assert layout.state.error == "Marque uma coluna."
    assert not layout.blocked


def test_read_runs_on_the_caller_thread_before_the_worker(
    build: Callable[..., ft.Control], xlsx_file: Path
) -> None:
    view = build(
        PAGE_HEAD + "    import threading\n\n"
        "    def read():\n"
        "        return {'thread': threading.current_thread().name}\n"
        "    return PageView(both, read)\n"
    )
    layout, page = parts(view)
    attach(view, xlsx_file)

    assert layout.prepare is not None
    layout.prepare()

    assert page.read() == {"thread": threading.current_thread().name}


def test_updated_plugin_is_remounted(tmp_path: Path) -> None:
    def install(version: str, text: str) -> Path:
        source = tmp_path / version
        (source / "lib").mkdir(parents=True)
        (source / "plugin.toml").write_text(
            MANIFEST.replace("1.0.0", version), encoding="utf-8"
        )
        (source / "lib" / "main.py").write_text(
            PLAIN_PAGE.replace("corpo", text), encoding="utf-8"
        )
        archive = build_package(source, tmp_path / f"{version}.tar.xz")
        return archive

    plugins = PluginsPage(root=tmp_path / "plugins")
    plugins.install(install("1.0.0", "antigo"))
    first = plugins.tool_page("autor.pagina")
    plugin_page_of(first).show()  # pyright: ignore[reportOptionalMemberAccess]  # é página
    plugins._install_files(install("2.0.0", "novo"), replace=True)
    plugins._after_change("autor.pagina")
    second = plugins.tool_page("autor.pagina")
    plugin_page_of(second).show()  # pyright: ignore[reportOptionalMemberAccess]  # idem

    assert second is not first
    assert "novo" in texts(parts(second)[1].body)  # pyright: ignore[reportArgumentType]  # idem


@pytest.mark.parametrize("ending", ["cancel", "error"])
def test_waiting_step_is_wired_to_the_run(
    build: Callable[..., ft.Control],
    xlsx_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    ending: str,
) -> None:
    source = PAGE_HEAD + "    return PageView(both, dict)\n"
    source = source.replace(
        "def run(request):\n    return None\n",
        "def run(request):\n"
        "    import time\n"
        "    from xl_utils.shared.plugins.api import CustomScreen, CustomView\n\n"
        "    screen = CustomScreen(\n"
        "        'Qual?', lambda _c: CustomView(ft.Text('x'), lambda: 'sim')\n"
        "    )\n"
        "    request.ui.ask(screen)\n"
        "    while not request.cancel.cancelled:\n"
        "        time.sleep(0.01)\n"
        "        if (request.data_dir / 'fim').exists():\n"
        "            raise RuntimeError('falhou')\n",
    )
    view = build(source)
    layout, _ = parts(view)
    attach(view, xlsx_file)
    questions = questions_of(view)
    assert questions is not None
    with loop_page() as page:
        monkeypatch.setattr(layout, "_page", lambda: page)
        layout.runner._begin(layout.inputs.check_formats())
        done = threading.Thread(target=layout.runner._execute_sync, daemon=True)
        done.start()
        wait_for(lambda: questions.step is not None)
        on_loop(page, questions._continue_clicked)
        step = questions.step
        assert step is not None
        stage = ProgressEvent(kind="stage", total=0, completed=0, line="Somando")
        on_loop(page, lambda: layout.result.apply_progress(stage))
        assert step.wait.text.value == "Somando"
        if ending == "cancel":
            on_loop(page, questions.cancel)
            assert layout.runner._token is not None
            assert layout.runner._token.cancelled
        else:
            for data in (tmp for tmp in xlsx_file.parent.rglob("data") if tmp.is_dir()):
                (data / "fim").touch()
        done.join(2)
        assert not done.is_alive()
        wait_for(lambda: questions.step is None)


def test_page_plugin_can_ask_during_run(
    build: Callable[..., ft.Control],
    xlsx_file: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = PAGE_HEAD + "    return PageView(both, dict)\n"
    source = source.replace(
        "def run(request):\n    return None\n",
        "def run(request):\n"
        "    from xl_utils.shared.plugins.api import (\n"
        "        CustomScreen, CustomView, PluginResult\n"
        "    )\n\n"
        "    screen = CustomScreen(\n"
        "        'Qual?', lambda _c: CustomView(ft.Text('x'), lambda: 'sim')\n"
        "    )\n"
        "    return PluginResult(message=request.ui.ask(screen).value)\n",
    )
    view = build(source)
    layout, _ = parts(view)
    attach(view, xlsx_file)
    questions = questions_of(view)
    assert questions is not None
    with loop_page() as page:
        monkeypatch.setattr(layout, "_page", lambda: page)
        done = threading.Thread(target=layout.runner._execute_sync, daemon=True)
        layout.runner._begin(layout.inputs.check_formats())
        done.start()
        wait_for(lambda: questions.step is not None)
        on_loop(page, questions._continue_clicked)
        done.join(2)
        wait_for(lambda: questions.step is None)  # o fim fecha o passo

    assert layout.result.status == "Pagina"
