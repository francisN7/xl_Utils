"""Canal plugin ↔ tela: esperar, cancelar e testar sem tela."""

from __future__ import annotations

import threading
from functools import partial

import pytest

from xl_utils.core.plugins.custom_screen import (
    CustomAnswer,
    CustomScreen,
    CustomView,
)
from xl_utils.core.plugins.errors import PluginError
from xl_utils.shared.plugins.ui_bridge import (
    AskCancelled,
    PendingAsk,
    ScriptedUI,
    UiBridge,
)
from xl_utils.shared.progress import CancelToken

SCREEN = CustomScreen("t", lambda _context: CustomView(None, lambda: None))
TIMEOUT = 5


class Run:
    """Roda ``ask`` em outra thread, como o ``run`` de um plugin."""

    def __init__(self, questions: int = 1) -> None:
        self.token = CancelToken()
        self.results: list[object] = []
        self.pending: list[PendingAsk] = []
        self._shown = threading.Semaphore(0)
        self._bridge = UiBridge(self._present, self.token)
        self._questions = questions
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _present(self, _screen: object, pending: PendingAsk) -> None:
        self.pending.append(pending)
        self._shown.release()

    def _run(self) -> None:
        try:
            for _ in range(self._questions):
                self.results.append(self._bridge.ask(SCREEN))
        except AskCancelled as error:
            self.cancelled_on_wake = self.token.cancelled
            self.results.append(error)
        except PluginError as error:
            self.results.append(error)

    def shown(self) -> PendingAsk:
        assert self._shown.acquire(timeout=TIMEOUT)
        return self.pending[-1]

    def join(self) -> None:
        self.thread.join(timeout=TIMEOUT)
        assert not self.thread.is_alive()


def test_three_questions_in_sequence_receive_the_answers() -> None:
    run = Run(questions=3)
    answers = [CustomAnswer(text) for text in ("1", "2", "3")]
    for answer in answers:
        run.shown().answer(answer)
    run.join()
    assert run.results == answers


@pytest.mark.parametrize("how", ["cancel", "close"])
def test_cancel_and_close_release_the_wait(how: str) -> None:
    run = Run()
    pending = run.shown()
    if how == "cancel":
        run.token.cancel()
    else:
        pending.close()
    run.join()
    assert isinstance(run.results[0], AskCancelled)
    assert run.cancelled_on_wake


def test_close_after_the_answer_does_not_cancel_the_run() -> None:
    run = Run()
    pending = run.shown()
    answer = CustomAnswer("certo")
    pending.answer(answer)
    pending.close()
    pending.answer("errado")  # pyright: ignore[reportArgumentType]  # tarde: nem chega a validar
    run.join()
    assert run.results == [answer]
    assert not run.token.cancelled
    assert pending.done


def test_invalid_answer_keeps_waiting_and_only_the_first_one_counts() -> None:
    run = Run()
    pending = run.shown()
    with pytest.raises(PluginError):
        pending.answer("errado")  # pyright: ignore[reportArgumentType]  # inválida
    assert run.thread.is_alive()
    pending.answer(CustomAnswer("certo"))
    pending.answer(CustomAnswer("tarde"))
    run.join()
    assert run.results == [CustomAnswer("certo")]


def test_ask_after_cancel_does_not_open_a_screen() -> None:
    token = CancelToken()
    token.cancel()
    bridge = UiBridge(lambda *_: pytest.fail("abriu tela"), token)
    with pytest.raises(AskCancelled):
        bridge.ask(SCREEN)


def test_scripted_ui_answers_in_order_cancels_and_runs_out() -> None:
    answer = CustomAnswer("x")
    ui = ScriptedUI([answer, AskCancelled()])
    assert ui.ask(SCREEN) is answer
    with pytest.raises(AskCancelled):
        ui.ask(SCREEN)
    with pytest.raises(PluginError) as error:
        ui.ask(SCREEN)
    assert error.value.code == "answers_missing"
    assert len(ui.screens) == 3


def test_fail_wakes_the_run_with_the_error_without_cancelling() -> None:
    run = Run()
    pending = run.shown()
    error = PluginError("screen_failed", "A tela do plugin falhou.")
    pending.fail(error)
    pending.answer(CustomAnswer("tarde"))
    run.join()
    assert run.results == [error]
    assert not run.token.cancelled


def test_fail_after_the_answer_has_no_effect() -> None:
    run = Run()
    pending = run.shown()
    answer = CustomAnswer("1")
    pending.answer(answer)
    pending.fail(PluginError("screen_failed", "tarde"))
    run.join()
    assert run.results == [answer]


def test_scripted_custom_screen_keeps_the_value_out_of_repr() -> None:
    screen = CustomScreen("Área", lambda _context: CustomView(None, lambda: None))
    answer = CustomAnswer("valor de celula")
    assert ScriptedUI([answer]).ask(screen) is answer
    assert "celula" not in repr(answer)


def test_scripted_custom_screen_rejects_another_answer_type() -> None:
    screen = CustomScreen("Área", lambda _context: CustomView(None, lambda: None))
    with pytest.raises(PluginError) as error:
        ScriptedUI(["outra"]).ask(screen)  # pyright: ignore[reportArgumentType]  # inválida
    assert error.value.code == "answer_invalid"


@pytest.mark.parametrize(("title", "build"), [(" ", print), ("Área", None)])
def test_bad_custom_screen_fails(title: str, build: object) -> None:
    with pytest.raises(PluginError) as error:
        CustomScreen(title, build)  # pyright: ignore[reportArgumentType]  # inválido
    assert error.value.code == "screen_invalid"


def test_custom_screen_and_view_keep_cell_values_out_of_repr() -> None:
    screen = CustomScreen("Área", partial(print, ["valor de celula"]))
    view = CustomView(["valor de celula"], partial(str, "valor de celula"))
    assert "celula" not in repr(screen)
    assert "celula" not in repr(view)
