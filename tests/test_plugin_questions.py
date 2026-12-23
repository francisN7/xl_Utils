"""Perguntas de plugin na tela, com o ``run`` numa thread e um loop real."""

from __future__ import annotations

import logging
import threading
from collections.abc import Iterator
from pathlib import Path

import flet as ft
import pytest
from loop_page import LoopPage, loop_page, on_loop, wait_for

from xl_utils.core.plugins.custom_screen import (
    CustomAnswer,
    CustomScreen,
    CustomView,
    ScreenContext,
)
from xl_utils.core.plugins.errors import PluginError
from xl_utils.shared.plugins.ui_bridge import AskCancelled, UiBridge
from xl_utils.shared.progress import CancelToken
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.components.plugin_questions import PluginQuestions, ScreenFailed
from xl_utils.ui.components.plugin_step import (
    MAX_WIDTH,
    WIDE_WIDTH,
    context_line,
)

SECRET = "CELULA-SENTINELA"


@pytest.fixture
def page() -> Iterator[LoopPage]:
    with loop_page() as fake:
        yield fake


class Ask:
    """``ask`` numa thread, como no ``run`` do plugin."""

    def __init__(self, page: LoopPage, screen: object, *, visible: bool = True) -> None:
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


def form_screen(**options: bool) -> CustomScreen:
    def build(_context: object) -> CustomView:
        return CustomView(ft.Text("x"), lambda: -3)

    return CustomScreen("Pergunta", build, "Aviso", **options)


def test_answer_returns_to_the_run_and_closes(page: LoopPage) -> None:
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.step)

    on_loop(page, ask.questions._continue_clicked)
    on_loop(page, ask.questions._continue_clicked)  # clique duplo
    ask.join()

    assert ask.answer == CustomAnswer(-3)
    assert ask.questions.step is None
    assert not ask.token.cancelled


def test_cancel_confirms_first(page: LoopPage) -> None:
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.step)

    on_loop(page, ask.questions._cancel_clicked)
    assert page.dialogs and ask.thread.is_alive()

    leave = page.dialogs[0].actions[1]
    on_loop(page, lambda: leave.on_click(None))  # pyright: ignore[reportAttributeAccessIssue, reportOptionalCall]  # botão
    ask.join()
    assert isinstance(ask.error, AskCancelled)
    assert ask.token.cancelled


@pytest.mark.parametrize("stage", ["build", "read"])
def test_plugin_failure_keeps_only_the_type(
    page: LoopPage, stage: str, caplog: pytest.LogCaptureFixture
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


def test_value_error_from_read_keeps_the_screen(page: LoopPage) -> None:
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


def test_abort_wakes_the_run_before_and_after_opening(page: LoopPage) -> None:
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


def test_waits_for_the_page_to_be_visible(page: LoopPage) -> None:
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


@pytest.mark.parametrize("wide", [False, True])
def test_wide_screen_gets_the_width_and_scrolls_itself(
    page: LoopPage, wide: bool
) -> None:
    widths: list[float] = []

    def build(context: ScreenContext) -> CustomView:
        widths.append(context.width)
        return CustomView(None, lambda: 1)

    ask = Ask(page, CustomScreen("Livre", build, wide=wide))
    wait_for(lambda: ask.questions.step)
    step = ask.questions.step
    assert step is not None
    limit = WIDE_WIDTH if wide else MAX_WIDTH
    box = step.control.content
    assert box.max_width == limit  # pyright: ignore[reportOptionalMemberAccess, reportAttributeAccessIssue]  # moldura
    assert (step.middle.scroll is None) is wide
    assert widths == [] or widths[0] <= limit

    on_loop(page, ask.questions.cancel)
    ask.join()


def test_step_texts() -> None:
    assert context_line([], 3) == ""
    assert context_line([Path("a.xlsx")], None) == "a.xlsx"
    assert context_line([Path("a"), Path("b")], 5000) == "2 arquivos · 5.000 linhas"


def test_invalid_plugin_control_fails_the_screen_without_hanging(
    page: LoopPage, caplog: pytest.LogCaptureFixture
) -> None:
    def refuse() -> None:
        raise ValueError(SECRET)

    screen = CustomScreen("Livre", lambda _c: CustomView(None, lambda: 1))
    ask = Ask(page, screen, visible=False)
    wait_for(lambda: ask.questions.asking)
    # O Flet só valida o controle no ``update`` do painel.
    ask.questions._overlay.show = refuse
    on_loop(page, lambda: ask.questions.set_visible(True))
    ask.join()

    assert isinstance(ask.error, ScreenFailed)
    assert ask.error.kind == "ValueError"
    assert SECRET not in str(ask.error) and SECRET not in caplog.text
    assert ask.questions.step is None


def test_second_question_is_refused_and_the_first_stays(page: LoopPage) -> None:
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.step)
    refused: list[BaseException] = []

    def second() -> None:
        try:
            UiBridge(ask.questions.present, ask.token).ask(form_screen())
        except PluginError as error:
            refused.append(error)

    other = threading.Thread(target=second, daemon=True)
    other.start()
    other.join(2)

    assert not other.is_alive() and refused
    assert ask.questions.asking
    on_loop(page, ask.questions.cancel)
    ask.join()
