"""Controle da página do plugin que levanta, com uma ``Session`` de verdade."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

import flet as ft
import pandas as pd
import pytest
from plugin_helpers import installed_plugin
from test_plugin_events import SECRET, App, run
from test_plugin_page_host import MANIFEST, parts, texts

from xl_utils.shared.plugins.loader import PluginLoader
from xl_utils.shared.progress import CancelToken
from xl_utils.ui.pages.plugin_tool import build_plugin_page, plugin_page_of

PAGE = f"""\
import flet as ft

from xl_utils.shared.plugins.api import PageView


def run(request):
    return None


def boom(event):
    raise KeyError("{SECRET}")


def ask(event):
    button = ft.TextButton("Dentro do diálogo", on_click=boom)
    event.page.show_dialog(ft.AlertDialog(title=ft.Text("a"), actions=[button]))


def page(ctx):
    mine = ft.Column(
        [ft.Button("Quebrar", on_click=boom), ft.Button("Abrir", on_click=ask)]
    )
    return PageView(ctx.split([ctx.attachments, mine], ctx.result), dict)
"""


def find(control: object, label: str) -> ft.Control | None:
    """O botão com este rótulo, em qualquer ponto da árvore."""
    if isinstance(control, ft.Button | ft.TextButton) and control.content == label:
        return control
    for name in ("content", "controls", "actions"):
        child = getattr(control, name, None)
        for item in child if isinstance(child, list) else [child]:
            if isinstance(item, ft.Control) and (found := find(item, label)):
                return found
    return None


def nothing(_layout: object) -> None:
    pass


def started(layout) -> None:
    layout.runner._token = CancelToken()


def running(layout) -> None:
    started(layout)
    layout.result.set_running()
    layout.busy.set("run")


def unsaved(layout) -> None:
    started(layout)
    layout.result.set_ready({"r": pd.DataFrame({"a": [1]})}, "Pronto para salvar")


def failed_run(layout) -> None:
    started(layout)
    layout.result.set_error("Falhou", retry=True)


def refused(layout) -> None:
    layout.result.set_error("Confira a seleção")


@pytest.mark.parametrize(
    ("prepare", "detail", "keeps"),
    [
        (nothing, "O erro foi do tipo KeyError. Nada foi lido nem gravado.", False),
        (running, "Erro do tipo KeyError. A execução continua.", True),
        (unsaved, "Erro do tipo KeyError. Confira o resultado antes de salvar.", True),
        (failed_run, "Erro do tipo KeyError.", True),
        (refused, "O erro foi do tipo KeyError. Nada foi lido nem gravado.", False),
    ],
    ids=["antes", "executando", "sem_salvar", "acabou", "recusada"],
)
@pytest.mark.parametrize("label", ["Quebrar", "Dentro do diálogo"])
def test_failing_control(
    tmp_path: Path,
    prepare: Callable,
    detail: str,
    keeps: bool,
    label: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    loader = PluginLoader()
    plugin = installed_plugin(
        tmp_path,
        plugin_id="autor.pagina",
        manifest=MANIFEST,
        files={"main.py": PAGE},
    )

    async def scenario() -> None:
        app = App()
        view = build_plugin_page(plugin, loader=loader)
        app.page.add(view)
        custom = plugin_page_of(view)
        assert custom is not None
        custom.show()
        layout, _ = parts(view)
        target = find(custom.body, "Quebrar")
        if label != "Quebrar":
            opener = find(custom.body, "Abrir")
            assert opener is not None
            await app.fire(opener)
            target = find(app.page._dialogs.controls[-1], label)
        assert target is not None
        prepare(layout)
        app.connection.actions.clear()

        await app.fire(target)

        assert not app.crashed
        shown = texts(custom.body)
        assert any(text.startswith(detail) for text in shown)
        assert find(custom.body, "Quebrar") is None
        assert layout.blocked and layout._run_button.disabled
        assert layout.badge.text == "Com erro"
        assert not layout.result.actions._retry_button.visible or not keeps
        if keeps:  # anexos travados, para o resultado não se perder
            assert all(item._busy for item in layout.inputs.file_input_controls())
        assert (layout.attachments.page is not None) if keeps else True
        assert ("Resultado" in shown) is keeps
        everything = "".join(shown) + layout.result.log.text
        assert SECRET not in everything + layout.result.diagnostics

        # O resto do app responde e o aviso acompanha a execução.
        if prepare is running:
            unsaved(layout)
            layout.busy.set("")
            assert any("antes de salvar" in text for text in texts(custom.body))
            assert layout._run_button.disabled

    try:
        run(scenario)
    finally:
        loader.forget()
    assert SECRET not in caplog.text


def test_app_control_inside_the_body_is_not_the_plugin(tmp_path: Path) -> None:
    loader = PluginLoader()
    plugin = installed_plugin(
        tmp_path,
        plugin_id="autor.pagina",
        manifest=MANIFEST,
        files={"main.py": PAGE},
    )

    async def scenario() -> None:
        app = App()
        view = build_plugin_page(plugin, loader=loader)
        app.page.add(view)
        custom = plugin_page_of(view)
        assert custom is not None
        custom.show()
        layout, _ = parts(view)

        def app_boom() -> None:
            raise RuntimeError("do app")

        button = ft.Button("app", on_click=app_boom)
        layout.attachments.controls.append(button)  # pyright: ignore[reportAttributeAccessIssue]
        layout.attachments.update()

        await app.fire(button)

        assert app.crashed and not layout.blocked

    try:
        run(scenario)
    finally:
        loader.forget()


def test_changed_failure_after_a_run_keeps_the_result(
    tmp_path: Path,
) -> None:
    loader = PluginLoader()
    source = PAGE.replace(
        "    return PageView(ctx.split([ctx.attachments, mine], ctx.result), dict)",
        "    def changed():\n"
        f"        raise KeyError('{SECRET}')\n"
        "    body = ctx.split([ctx.attachments, mine], ctx.result)\n"
        "    return PageView(body, dict, changed)",
    )
    plugin = installed_plugin(
        tmp_path,
        plugin_id="autor.pagina",
        manifest=MANIFEST,
        files={"main.py": source},
    )

    async def scenario() -> None:
        app = App()
        view = build_plugin_page(plugin, loader=loader)
        app.page.add(view)
        custom = plugin_page_of(view)
        assert custom is not None
        custom.show()
        layout, _ = parts(view)
        unsaved(layout)

        custom.changed()

        assert layout.result.kind == "ready"
        assert any("antes de salvar" in text for text in texts(custom.body))
        custom.dispose()
        assert not any(app.page._xl_plugin_failures.values())  # pyright: ignore[reportAttributeAccessIssue]

    try:
        run(scenario)
    finally:
        loader.forget()
