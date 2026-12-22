"""Perguntas de plugin na tela, com o ``run`` numa thread e um loop real."""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import flet as ft
import pytest

from xl_utils.core.plugins.custom_screen import CustomScreen, CustomView
from xl_utils.core.plugins.screens import Column, FormField, FormScreen, ReviewScreen
from xl_utils.shared.plugins.ui_bridge import AskCancelled, UiBridge
from xl_utils.shared.progress import CancelToken
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.components.plugin_form import PluginForm
from xl_utils.ui.components.plugin_questions import PluginQuestions, ScreenFailed
from xl_utils.ui.components.plugin_step import context_line, missing_text

SECRET = "CELULA-SENTINELA"


class FakePage:
    width = 1200.0

    def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop
        self.dialogs: list[ft.AlertDialog] = []

    def run_task(self, handler: Callable, *args: object) -> None:
        asyncio.run_coroutine_threadsafe(handler(*args), self.loop)

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.dialogs.append(dialog)

    def pop_dialog(self) -> None:
        self.dialogs.pop()


@pytest.fixture
def page() -> Iterator[FakePage]:
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    yield FakePage(loop)
    loop.call_soon_threadsafe(loop.stop)
    thread.join(2)
    loop.close()


def on_loop(page: FakePage, action: Callable[[], object]) -> None:
    async def run() -> None:
        action()

    asyncio.run_coroutine_threadsafe(run(), page.loop).result(2)


def wait_for(ready: Callable[[], object]) -> None:
    limit = time.monotonic() + 2
    while not ready():
        assert time.monotonic() < limit, "a tela não chegou"
        time.sleep(0.005)


class Ask:
    """``ask`` numa thread, como no ``run`` do plugin."""

    def __init__(self, page: FakePage, screen: object, *, visible: bool = True) -> None:
        self.token = CancelToken()
        self.questions = PluginQuestions(
            name="Teste",
            overlay=OverlayHost(),
            page=lambda: page,  # pyright: ignore[reportArgumentType, reportReturnType]  # dublê
            files=lambda: [Path("dados.xlsx")],
        )
        self.questions.set_visible(visible)
        self.answer: object = None
        self.error: BaseException | None = None
        self.screen = screen
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self) -> None:
        try:
            self.answer = UiBridge(self.questions.present, self.token).ask(
                self.screen  # pyright: ignore[reportArgumentType]  # tela do teste
            )
        except BaseException as error:  # entregue ao teste
            self.error = error

    def join(self) -> None:
        self.thread.join(2)
        assert not self.thread.is_alive(), "thread presa"


def form_screen() -> FormScreen:
    return FormScreen("Pergunta", (FormField("n", "Número", "int"),), "Aviso")


def test_answer_returns_to_the_run_and_closes(page: FakePage) -> None:
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.step)
    step, form = ask.questions.step, ask.questions.form
    assert step is not None and form is not None
    assert step.continue_button.disabled
    assert step.missing.value == "Falta responder: Número."

    on_loop(page, lambda: form.set_value("n", "-3"))
    assert not step.continue_button.disabled
    on_loop(page, ask.questions._continue_clicked)
    on_loop(page, ask.questions._continue_clicked)  # clique duplo
    ask.join()

    assert ask.answer.values["n"] == -3  # pyright: ignore[reportAttributeAccessIssue]  # FormAnswer
    assert ask.questions.step is None
    assert not ask.token.cancelled


def test_cancel_untouched_form_closes_without_dialog(page: FakePage) -> None:
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.step)

    on_loop(page, ask.questions._cancel_clicked)
    ask.join()

    assert isinstance(ask.error, AskCancelled)
    assert ask.token.cancelled
    assert not page.dialogs


def test_cancel_edited_form_confirms_first(page: FakePage) -> None:
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.form)
    form = ask.questions.form
    assert form is not None

    on_loop(page, lambda: form.set_value("n", "1"))
    on_loop(page, ask.questions._cancel_clicked)
    assert page.dialogs and ask.thread.is_alive()

    leave = page.dialogs[0].actions[1]
    on_loop(page, lambda: leave.on_click(None))  # pyright: ignore[reportAttributeAccessIssue, reportOptionalCall]  # botão
    ask.join()
    assert isinstance(ask.error, AskCancelled)


@pytest.mark.parametrize("stage", ["build", "read"])
def test_plugin_failure_keeps_only_the_type(
    page: FakePage, stage: str, caplog: pytest.LogCaptureFixture
) -> None:
    def boom() -> object:
        raise KeyError(SECRET)

    def build(_context: object) -> CustomView:
        if stage == "build":
            boom()
        return CustomView(ft.Text("x"), boom)

    caplog.set_level(logging.DEBUG)
    ask = Ask(page, CustomScreen("Livre", build))
    if stage == "read":
        wait_for(lambda: ask.questions.step)
        on_loop(page, ask.questions._continue_clicked)
    ask.join()

    assert isinstance(ask.error, ScreenFailed)
    assert ask.error.kind == "KeyError"
    assert ask.error.__context__ is None and ask.error.__cause__ is None
    assert SECRET not in str(ask.error) and SECRET not in caplog.text
    assert not ask.token.cancelled


def test_value_error_from_read_keeps_the_screen(page: FakePage) -> None:
    def read() -> object:
        raise ValueError("Falta a data.")

    ask = Ask(page, CustomScreen("Livre", lambda _c: CustomView(None, read)))
    wait_for(lambda: ask.questions.step)

    on_loop(page, ask.questions._continue_clicked)
    step = ask.questions.step
    assert step is not None and step.error_box.visible and ask.thread.is_alive()

    on_loop(page, ask.questions._cancel_clicked)
    assert page.dialogs, "a área livre sempre confirma"
    on_loop(page, ask.questions.cancel)
    ask.join()


def test_abort_wakes_the_run_before_and_after_opening(page: FakePage) -> None:
    opened = Ask(page, form_screen())
    wait_for(lambda: opened.questions.step)
    opened.token.cancel()
    opened.join()
    on_loop(page, opened.questions.dismiss)

    early = Ask(page, form_screen())
    early.token.cancel()
    early.join()

    assert isinstance(opened.error, AskCancelled)
    assert isinstance(early.error, AskCancelled)
    assert opened.questions.step is None


def test_waits_for_the_page_to_be_visible(page: FakePage) -> None:
    ask = Ask(page, form_screen(), visible=False)
    seen: list[bool] = []
    ask.questions.on_waiting = seen.append
    wait_for(lambda: ask.questions.asking)
    on_loop(page, lambda: None)
    assert ask.questions.step is None

    on_loop(page, lambda: ask.questions.set_visible(True))
    assert ask.questions.step is not None
    assert seen[-1] is False

    on_loop(page, ask.questions.cancel)
    ask.join()


def test_review_screen_is_unavailable(page: FakePage) -> None:
    screen = ReviewScreen("R", (Column("a", "A"),), ({"a": "x"},))
    ask = Ask(page, screen)
    ask.join()

    assert getattr(ask.error, "code", "") == "ui_unavailable"


def test_form_values_by_kind() -> None:
    screen = FormScreen(
        "F",
        (
            FormField("t", "Texto"),
            FormField("b", "Marca", "bool"),
            FormField("r", "Rádio", "choice", choices=("a", "b", "c", "d", "a")),
            FormField("l", "Lista", "choice", choices=("a", "b", "c", "d", "e")),
            FormField("m", "Colunas", "choice", choices=("x", "y"), multiple=True),
            FormField("i", "Número", "int", default=7),
        ),
    )
    form = PluginForm(screen)

    assert isinstance(form.inputs["r"], ft.RadioGroup)
    assert isinstance(form.inputs["l"], ft.Dropdown)
    assert form.missing == ["Rádio", "Lista", "Colunas"]
    assert not form.edited

    form.set_value("r", "b")
    form.set_value("l", "e")
    form.toggle("m", "y")
    form.toggle("m", "x")
    assert form.answer().values == {
        "t": "",
        "b": False,
        "r": "b",
        "l": "e",
        "m": ("x", "y"),
        "i": 7,
    }
    form.select_all("m", False)
    assert form.missing == ["Colunas"]
    form.set_value("i", "-")
    assert form.missing == ["Colunas", "Número"]


def test_step_texts() -> None:
    assert context_line([], 3) == ""
    assert context_line([Path("a.xlsx")], None) == "a.xlsx"
    assert context_line([Path("a"), Path("b")], 5000) == "2 arquivos · 5.000 linhas"
    assert missing_text(["A", "B"]) == "Faltam 2 respostas."
