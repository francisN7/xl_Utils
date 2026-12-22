"""Tela da revisão no host: resposta, lote, confirmações e desenho."""

from __future__ import annotations

import logging
from collections.abc import Iterator

import flet as ft
import pytest
from loop_page import LoopPage, loop_page, on_loop, wait_for
from test_plugin_questions import SECRET, Ask

from xl_utils.core.plugins.review import RowFilter
from xl_utils.core.plugins.screens import Column, ReviewScreen
from xl_utils.shared.plugins.ui_bridge import AskCancelled
from xl_utils.ui.components.plugin_review import PluginReview

ACTIONS = ("Aceitar", "Revisar", "Ignorar")


@pytest.fixture
def page() -> Iterator[LoopPage]:
    with loop_page() as fake:
        yield fake


def review_screen(count: int = 3, *, pending: bool = True) -> ReviewScreen:
    columns = (
        Column("original", "Original"),
        Column("nome", "Nome", editable=True),
        Column("acao", "Ação", "choice", editable=True, choices=ACTIONS),
    )
    rows = tuple(
        {
            "original": f"{SECRET} {i}",
            "nome": f"Nome {i}",
            "acao": "Revisar" if i == 1 else "Aceitar",
        }
        for i in range(count)
    )
    options = {"pending": ("acao", "Revisar")} if pending else {}
    return ReviewScreen("Revisão", columns, rows, **options)


def mounted(page: LoopPage, screen: ReviewScreen) -> tuple[Ask, PluginReview]:
    ask = Ask(page, screen)
    wait_for(lambda: ask.questions.step)
    assert ask.questions.review is not None
    return ask, ask.questions.review


def press(page: LoopPage, button: int) -> None:
    action = page.dialogs[-1].actions[button]
    on_loop(page, lambda: action.on_click(None))  # pyright: ignore[reportAttributeAccessIssue, reportOptionalCall]  # botão


def test_batch_answer_returns_every_row(page: LoopPage) -> None:
    ask, review = mounted(page, review_screen())
    assert list(review.checks) == [1]  # abre nas pendentes

    on_loop(page, lambda: review.select(1, True))
    assert review.batch_bar.visible
    review.batch_choice.value = "Ignorar"
    on_loop(page, review.apply_batch)
    on_loop(page, ask.questions._continue_clicked)
    ask.join()

    assert not page.dialogs
    rows = ask.answer.rows  # pyright: ignore[reportAttributeAccessIssue]  # ReviewAnswer
    assert [row["acao"] for row in rows] == ["Aceitar", "Ignorar", "Aceitar"]


def test_continue_with_pending_rows_asks_first(page: LoopPage) -> None:
    ask, _review = mounted(page, review_screen())

    on_loop(page, ask.questions._continue_clicked)
    assert page.dialogs and ask.thread.is_alive()
    assert page.dialogs[0].title.value == "Ainda há 1 linha pendente"  # pyright: ignore[reportOptionalMemberAccess, reportAttributeAccessIssue]  # título
    press(page, 1)
    ask.join()

    assert len(ask.answer.rows) == 3  # pyright: ignore[reportAttributeAccessIssue]  # ReviewAnswer


def test_cancel_confirms_only_after_an_edit(page: LoopPage) -> None:
    ask, _review = mounted(page, review_screen())
    on_loop(page, ask.questions._cancel_clicked)
    ask.join()
    assert isinstance(ask.error, AskCancelled) and not page.dialogs

    edited, review = mounted(page, review_screen())
    on_loop(page, lambda: review.edit(1, "nome", "Outro"))
    on_loop(page, edited.questions._cancel_clicked)
    assert page.dialogs and edited.thread.is_alive()
    press(page, 1)
    edited.join()
    assert isinstance(edited.error, AskCancelled)


def test_five_thousand_rows_mount_only_the_page_and_log_nothing(
    page: LoopPage, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    ask, review = mounted(page, review_screen(5000, pending=False))
    assert len(review.checks) == 50
    on_loop(page, lambda: review.go_to(99))
    assert review.page_text.value == "Página 100 de 100"
    on_loop(page, lambda: review.pick_filter(RowFilter("choice", "Ignorar")))
    assert not review.checks and not review.pager.visible
    on_loop(page, review.clear_search)
    assert len(review.checks) == 50
    on_loop(page, ask.questions.cancel)
    ask.join()

    assert SECRET not in caplog.text and SECRET not in str(ask.error)


def test_search_waits_and_keeps_only_the_last_key(page: LoopPage) -> None:
    ask, review = mounted(page, review_screen(20, pending=False))

    def type_(text: str) -> None:
        review.search.value = text
        page.run_task(review._search)

    on_loop(page, lambda: type_("nome 1"))
    on_loop(page, lambda: type_("nome 19"))
    wait_for(lambda: review.state.query == "nome 19")
    assert list(review.checks) == [19]
    on_loop(page, ask.questions.cancel)
    ask.join()


def test_window_width_switches_between_table_and_blocks(page: LoopPage) -> None:
    ask, review = mounted(page, review_screen())
    assert review.resize(1100) is False
    assert review.resize(500) is True
    block = review.body.controls[1]
    assert isinstance(block, ft.Container) and isinstance(block.content, ft.Column)
    on_loop(page, ask.questions.cancel)
    ask.join()


def test_cell_that_cannot_be_shown_fails_without_leaking(
    page: LoopPage, caplog: pytest.LogCaptureFixture
) -> None:
    class Broken:
        def __str__(self) -> str:
            raise KeyError(SECRET)

    screen = ReviewScreen("R", (Column("a", "A"),), ({"a": Broken()},))
    ask = Ask(page, screen)
    ask.join()

    assert getattr(ask.error, "kind", "") == "KeyError"
    assert SECRET not in str(ask.error) and SECRET not in caplog.text


def test_host_resize_switches_to_blocks_and_back(page: LoopPage) -> None:
    ask, review = mounted(page, review_screen())
    on_loop(page, lambda: ask.questions.resize(600))
    assert isinstance(review.lines[1].content, ft.Column)
    on_loop(page, lambda: ask.questions.resize(1400))
    assert isinstance(review.lines[1].content, ft.Row)
    on_loop(page, ask.questions.cancel)
    ask.join()


def test_selecting_paints_the_row_and_the_page_box(page: LoopPage) -> None:
    ask, review = mounted(page, review_screen(pending=False))
    box = review.page_check
    assert box is not None
    for row in (0, 1, 2):
        on_loop(page, lambda row=row: review.select(row, True))
    assert box.value and review.lines[0].bgcolor
    on_loop(page, lambda: review.select(0, False))
    assert not box.value and not review.lines[0].bgcolor
    on_loop(page, ask.questions.cancel)
    ask.join()


def test_cell_with_line_break_is_edited_in_a_multiline_field(page: LoopPage) -> None:
    screen = ReviewScreen(
        "R", (Column("a", "A", editable=True),), ({"a": "x\ny"}, {"a": "z"})
    )
    ask, review = mounted(page, screen)
    fields = [review.cells[row, "a"] for row in (0, 1)]
    assert [field.multiline for field in fields]  # pyright: ignore[reportAttributeAccessIssue]  # TextField == [True, False]
    on_loop(page, ask.questions.cancel)
    ask.join()
