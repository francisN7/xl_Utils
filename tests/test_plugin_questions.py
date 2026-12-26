"""Perguntas de plugin na tela, com o ``run`` numa thread e um loop real."""

from __future__ import annotations

import contextlib
import logging
import threading
import time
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
from xl_utils.shared.progress import CancelToken, ProgressEvent, ProgressKind
from xl_utils.ui.components import plugin_questions
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.components.plugin_questions import PluginQuestions, ScreenFailed
from xl_utils.ui.components.plugin_step import (
    MAX_WIDTH,
    WIDE_WIDTH,
    PluginStep,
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
            package="pacote",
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
    assert not ask.token.cancelled
    # O passo fica até a próxima pergunta ou o fim da execução.
    assert ask.questions.step is not None and not ask.questions.asking
    on_loop(page, ask.questions.dismiss)
    assert ask.questions.step is None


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


@pytest.mark.parametrize("answered", [False, True])
def test_failing_control_of_the_free_area(page: LoopPage, answered: bool) -> None:
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.step)
    area = ask.questions.area
    assert area is not None
    (callback,) = area.control._xl_plugin_owner  # pyright: ignore[reportAttributeAccessIssue]
    if answered:
        on_loop(page, ask.questions._continue_clicked)
        ask.join()

    on_loop(page, lambda: callback("KeyError"))
    ask.join()

    assert ask.questions.step is None and not ask.token.cancelled
    if answered:  # só tira a tela; a execução segue
        assert ask.error is None
    else:
        assert isinstance(ask.error, ScreenFailed)


def test_failing_plugin_dialog_takes_the_screen_down(page: LoopPage) -> None:
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.step)
    (report,) = page._xl_plugin_failures["pacote"]  # pyright: ignore[reportAttributeAccessIssue]

    on_loop(page, lambda: report("KeyError"))
    ask.join()

    assert isinstance(ask.error, ScreenFailed) and ask.questions.step is None
    assert not page._xl_plugin_failures["pacote"]  # pyright: ignore[reportAttributeAccessIssue]


def test_late_failure_spares_the_next_question(page: LoopPage) -> None:
    first = Ask(page, form_screen())
    wait_for(lambda: first.questions.step)
    (late,) = page._xl_plugin_failures["pacote"]  # pyright: ignore[reportAttributeAccessIssue]
    on_loop(page, first.questions.cancel)
    first.join()
    bridge = UiBridge(first.questions.present, CancelToken())

    def ask_again() -> None:
        with contextlib.suppress(AskCancelled):
            bridge.ask(form_screen())

    thread = threading.Thread(target=ask_again, daemon=True)
    thread.start()
    wait_for(lambda: first.questions.step)

    on_loop(page, lambda: late("KeyError"))

    assert first.questions.asking and first.questions.step is not None
    on_loop(page, first.questions.cancel)
    thread.join(2)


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


def answered(page: LoopPage) -> Ask:
    """Pergunta já respondida: o passo está à espera."""
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.step)
    on_loop(page, ask.questions._continue_clicked)
    ask.join()
    return ask


def waiting(ask: Ask) -> PluginStep:
    step = ask.questions.step
    assert step is not None
    wait_for(lambda: step.wait.control.visible)
    return step


def ask_again(ask: Ask) -> threading.Thread:
    """Segunda pergunta da mesma execução."""

    def run() -> None:
        with contextlib.suppress(AskCancelled, PluginError):
            UiBridge(ask.questions.present, ask.token).ask(form_screen())

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread


def press_leave(page: LoopPage) -> None:
    leave = page.dialogs[0].actions[1]
    on_loop(page, lambda: leave.on_click(None))  # pyright: ignore[reportAttributeAccessIssue, reportOptionalCall]  # botão


def test_wait_notice_only_after_the_delay(page: LoopPage) -> None:
    ask = answered(page)
    step = waiting(ask)

    assert step.continue_button.disabled
    assert not step.middle.disabled
    assert step.wait.text.value == "Trabalhando…" and step.wait.bar.value is None


def test_quick_next_question_never_shows_the_notice(page: LoopPage) -> None:
    ask = answered(page)
    first = ask.questions.step
    assert first is not None and not first.wait.control.visible
    assert not first.continue_button.disabled

    second = ask_again(ask)
    wait_for(lambda: ask.questions.step is not first and ask.questions.asking)
    time.sleep(plugin_questions.WAIT_DELAY + 0.1)

    assert ask.questions._overlay.control.visible
    assert not first.wait.control.visible
    on_loop(page, ask.questions.cancel)
    second.join(2)
    assert not second.is_alive()


def event(
    kind: ProgressKind, completed: int = 0, total: int = 1200, line: str = ""
) -> ProgressEvent:
    return ProgressEvent(kind=kind, total=total, completed=completed, line=line)


def test_progress_reaches_the_waiting_step(page: LoopPage) -> None:
    ask = Ask(page, form_screen())
    wait_for(lambda: ask.questions.step)
    step = ask.questions.step
    assert step is not None
    # Antes da resposta não conta.
    on_loop(page, lambda: ask.questions.apply_progress(event("stage", line="velho")))
    on_loop(page, ask.questions._continue_clicked)
    ask.join()

    def apply(item: ProgressEvent) -> tuple[object, object, object]:
        on_loop(page, lambda: ask.questions.apply_progress(item))
        return step.wait.text.value, step.wait.bar.value, step.wait.semantics.label

    assert step.wait.text.value == "Trabalhando…"
    compare = "Comparando linhas"
    assert apply(event("stage", line=compare)) == (compare, None, compare)
    assert apply(event("file_done", 640)) == (
        f"{compare} · 640 de 1.200",
        640 / 1200,
        compare,
    )
    assert apply(event("file_done", 1200)) == (compare, None, compare)
    assert apply(event("file_done", total=0)) == (compare, None, compare)
    name = ProgressEvent(
        kind="file_started", total=2, completed=0, index=1, name="a.xlsx"
    )
    assert apply(name)[:2] == ("Arquivo 1 de 2: a.xlsx", None)
    done = ("Arquivo 1 de 2 concluído(s)", 0.5)
    assert apply(event("file_done", 1, 2))[:2] == done
    assert apply(event("finish", 2, 2))[:2] == done
    on_loop(page, ask.questions.dismiss)


def test_reduced_motion_hides_only_the_endless_bar(
    page: LoopPage, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def still() -> bool:
        return True

    monkeypatch.setattr(plugin_questions, "wants_less_motion", still)
    ask = answered(page)
    step = waiting(ask)

    assert not step.wait.bar.visible
    on_loop(page, lambda: ask.questions.apply_progress(event("file_done", 600)))
    assert step.wait.bar.visible
    on_loop(page, ask.questions.dismiss)


def test_cancel_while_waiting_cancels_the_run(page: LoopPage) -> None:
    ask = answered(page)
    ask.questions._cancel_run = ask.token.cancel

    on_loop(page, ask.questions._cancel_clicked)
    press_leave(page)

    assert ask.token.cancelled
    assert ask.questions.step is None and not page.dialogs


def test_end_of_run_closes_the_cancel_dialog(page: LoopPage) -> None:
    ask = answered(page)
    on_loop(page, ask.questions._cancel_clicked)
    assert page.dialogs

    ask.questions.dismiss_from_thread()

    wait_for(lambda: ask.questions.step is None)
    assert not page.dialogs and not ask.token.cancelled


def test_cancel_confirmed_after_the_next_question_closes_it(page: LoopPage) -> None:
    ask = answered(page)
    on_loop(page, ask.questions._cancel_clicked)
    second = ask_again(ask)
    wait_for(lambda: ask.questions.asking)

    press_leave(page)

    second.join(2)
    assert not second.is_alive() and ask.token.cancelled
    assert ask.questions.step is None


def test_next_question_out_of_view_mounts_on_return(page: LoopPage) -> None:
    ask = answered(page)
    first = ask.questions.step
    on_loop(page, lambda: ask.questions.set_visible(False))
    second = ask_again(ask)
    wait_for(lambda: ask.questions.asking and ask.questions.step is None)

    on_loop(page, lambda: ask.questions.set_visible(True))

    assert ask.questions.step is not None and ask.questions.step is not first
    on_loop(page, ask.questions.cancel)
    second.join(2)


def test_next_question_replaces_the_step_without_hiding(
    page: LoopPage, monkeypatch: pytest.MonkeyPatch
) -> None:
    hidden: list[bool] = []
    ask = answered(page)
    monkeypatch.setattr(ask.questions._overlay, "hide", lambda: hidden.append(True))
    first = ask.questions.step

    second = ask_again(ask)
    wait_for(lambda: ask.questions.step is not first and ask.questions.asking)

    assert not hidden
    on_loop(page, ask.questions.cancel)
    second.join(2)


def test_failed_second_screen_closes_the_waiting_step(page: LoopPage) -> None:
    def build(_context: object) -> CustomView:
        raise KeyError(SECRET)

    ask = answered(page)
    errors: list[BaseException] = []

    def run() -> None:
        try:
            UiBridge(ask.questions.present, ask.token).ask(CustomScreen("Livre", build))
        except ScreenFailed as error:
            errors.append(error)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(2)

    wait_for(lambda: ask.questions.step is None)
    assert errors and not ask.questions._overlay.control.visible
