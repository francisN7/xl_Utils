"""App: sair de uma pergunta aberta confirma; fechar o app cancela."""

from __future__ import annotations

from types import SimpleNamespace

import flet as ft
import pytest

from xl_utils import app
from xl_utils.shared import settings


class _Page:
    def __init__(self) -> None:
        self.window = SimpleNamespace(min_width=0, min_height=0, icon=None)
        self.width: float | None = None
        self.added: list[ft.Control] = []
        self.dialogs: list[ft.AlertDialog] = []

    def add(self, *controls: ft.Control) -> None:
        self.added.extend(controls)

    def update(self, *_args: object) -> None:
        pass

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.dialogs.append(dialog)

    def pop_dialog(self) -> None:
        self.dialogs.pop()


def test_close_and_disconnect_abort_plugin_pages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    aborted: list[object] = []
    monkeypatch.setattr(settings, "load_theme", lambda: "dark")
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)
    monkeypatch.setattr(app, "abort_tool_page", aborted.append)
    view = ft.Column()
    monkeypatch.setattr(app.PluginsPage, "tool_views", lambda _self: (view,))

    page = _Page()
    app.main(page)  # pyright: ignore[reportArgumentType]  # dublê
    page.on_close(None)  # pyright: ignore[reportAttributeAccessIssue]  # ligado pelo app
    page.on_disconnect(None)  # pyright: ignore[reportAttributeAccessIssue]  # idem

    assert aborted == [view, view]


class _Questions:
    """Pergunta sempre aberta, para observar o que o app faz com ela."""

    def __init__(self) -> None:
        self.asking = True
        self.visible: list[bool] = []
        self.confirms: list[dict] = []

    def set_visible(self, visible: bool) -> None:
        self.visible.append(visible)

    def cancel(self) -> None:
        self.asking = False

    def confirm(self, title: str, _text: str, **options: object) -> None:
        self.confirms.append({"title": title, **options})


def test_leaving_an_open_question_confirms_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "load_theme", lambda: "dark")
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)
    questions = _Questions()
    view = ft.Column()
    view.data = {"questions": questions}
    opened: list = []
    original = app.PluginsPage.__init__

    def init(self: object, **kwargs: object) -> None:
        opened.append(kwargs["on_open"])
        opened.append(kwargs["on_back"])
        original(self, **kwargs)  # pyright: ignore[reportArgumentType]  # embrulho

    monkeypatch.setattr(app.PluginsPage, "__init__", init)
    monkeypatch.setattr(app.PluginsPage, "tool_page", lambda _s, _id: view)
    monkeypatch.setattr(app.PluginsPage, "open_page", lambda _s, _id: view)
    monkeypatch.setattr(app.PluginsPage, "tool_views", lambda _s: (view,))
    page = _Page()
    app.main(page)  # pyright: ignore[reportArgumentType]  # dublê
    content = page.added[0].controls[1].controls[0]  # pyright: ignore[reportAttributeAccessIssue]  # shell
    on_open, on_back = opened

    on_open("autor.x")
    assert content.content is view
    assert questions.visible[-1] is True

    on_back()
    assert content.content is view, "não sai antes de confirmar"
    assert questions.confirms[-1]["title"] == "Sair desta tela cancela a execução"

    questions.confirms[-1]["on_stay"]()
    assert questions.asking

    on_back()
    questions.confirms[-1]["on_leave"]()
    assert not questions.asking
    assert content.content is not view
    assert questions.visible[-1] is False
