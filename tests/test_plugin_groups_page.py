"""Tela da confirmação de grupos no host: resposta, ações e desenho."""

from __future__ import annotations

import logging
from collections.abc import Iterator

import flet as ft
import pytest
from loop_page import LoopPage, loop_page, on_loop, wait_for
from test_plugin_questions import SECRET, Ask

from xl_utils.core.plugins.screens import (
    Column,
    Group,
    GroupDecision,
    GroupsAnswer,
    GroupsScreen,
)
from xl_utils.shared.plugins.ui_bridge import AskCancelled
from xl_utils.ui.components.plugin_groups import PluginGroups


@pytest.fixture
def page() -> Iterator[LoopPage]:
    with loop_page() as fake:
        yield fake


def groups_screen(sizes: tuple[int, ...] = (3, 2)) -> GroupsScreen:
    groups = tuple(
        Group(tuple({"nome": f"{SECRET} {i}"} for _ in range(size)))
        for i, size in enumerate(sizes)
    )
    return GroupsScreen("Grupos", (Column("nome", "Nome"),), groups)


def mounted(page: LoopPage, screen: GroupsScreen) -> tuple[Ask, PluginGroups]:
    ask = Ask(page, screen)
    wait_for(lambda: ask.questions.step)
    assert ask.questions.groups is not None
    return ask, ask.questions.groups


def continue_label(ask: Ask) -> object:
    assert ask.questions.step is not None
    return ask.questions.step.continue_button.content


def test_removing_rows_locks_the_merge_and_keeps_the_controls(page: LoopPage) -> None:
    ask, groups = mounted(page, groups_screen())
    card = groups.cards[0]
    arrow, check = card.arrow, card.check

    on_loop(page, lambda: groups.set_removed(0, 0, True))
    on_loop(page, lambda: groups.set_removed(0, 1, True))

    assert groups.cards[0].arrow is arrow and groups.cards[0].check is check
    assert check.disabled and not check.value
    assert card.count.value == "1 linha"
    assert card.warning.visible
    assert continue_label(ask) == "Continuar (1 mesclagem(ns))"

    on_loop(page, ask.questions._continue_clicked)
    ask.join()
    assert ask.answer == GroupsAnswer(
        (GroupDecision(False, (2,)), GroupDecision(True, (0, 1)))
    )


def test_bulk_filter_and_summary(page: LoopPage) -> None:
    ask, groups = mounted(page, groups_screen())

    on_loop(page, lambda: groups.merge_visible(False))
    assert continue_label(ask) == "Continuar (0 mesclagem(ns))"
    assert groups.summary.value == (
        "dados.xlsx · 2 grupos · 0 para mesclar · "
        "quem não for marcado continua separado"
    )

    on_loop(page, lambda: groups.pick_filter("merge"))
    assert not groups.cards
    assert groups.merge_shown.disabled
    assert groups.merge_shown.content == "Mesclar mostrados (0)"
    on_loop(page, groups.clear_search)
    assert list(groups.cards) == [0, 1]
    ask.questions.cancel()
    ask.join()


def test_only_the_page_becomes_controls(page: LoopPage) -> None:
    ask, groups = mounted(page, groups_screen((120, *[2] * 100)))

    assert list(groups.cards) == [0]
    assert len(groups.buttons) == 50
    assert groups.pager.visible
    on_loop(page, lambda: groups.go_to(2))
    assert len(groups.buttons) == 50  # 20 do grupo grande e 15 grupos de 2
    on_loop(page, lambda: groups.toggle(1))
    assert not groups.cards[1].body.controls
    ask.questions.cancel()
    ask.join()


def test_narrow_window_turns_rows_into_blocks(page: LoopPage) -> None:
    ask, groups = mounted(page, groups_screen())

    assert groups.resize(400)
    assert not groups.resize(300)
    assert len(groups.buttons) == 5
    ask.questions.cancel()
    ask.join()


def test_cancel_confirms_only_after_a_change(page: LoopPage) -> None:
    ask, _groups = mounted(page, groups_screen())
    on_loop(page, ask.questions._cancel_clicked)
    ask.join()
    assert isinstance(ask.error, AskCancelled) and not page.dialogs

    ask, groups = mounted(page, groups_screen())
    on_loop(page, lambda: groups.set_merge(0, False))
    on_loop(page, ask.questions._cancel_clicked)
    assert page.dialogs and ask.thread.is_alive()
    ask.questions.cancel()
    ask.join()


def test_empty_screen_answers_no_decision(page: LoopPage) -> None:
    ask, groups = mounted(page, groups_screen(()))

    assert not groups.band.visible
    assert not groups.pager.visible
    on_loop(page, ask.questions._continue_clicked)
    ask.join()
    assert ask.answer == GroupsAnswer(())


def test_failure_logs_only_the_type(
    page: LoopPage, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    ask, groups = mounted(page, groups_screen())

    on_loop(page, lambda: groups.set_removed(0, 99, True))
    ask.join()

    assert getattr(ask.error, "kind", "") == "ValueError"
    assert SECRET not in caplog.text
    assert isinstance(groups.body, ft.Column)


def test_search_waits_and_keeps_only_the_last_key(page: LoopPage) -> None:
    ask, groups = mounted(page, groups_screen())

    def type_(text: str) -> None:
        groups.search.value = text
        page.run_task(groups._search)

    on_loop(page, lambda: type_("nada"))
    on_loop(page, lambda: type_(f"{SECRET} 1"))
    wait_for(lambda: groups.state.query == f"{SECRET} 1")
    assert list(groups.cards) == [1]
    assert groups.merge_shown.content == "Mesclar mostrados (1)"
    ask.questions.cancel()
    ask.join()


def test_host_resize_switches_to_blocks_and_back(page: LoopPage) -> None:
    ask, groups = mounted(page, groups_screen())

    def first_row() -> ft.Control | None:
        return groups.cards[0].body.controls[-1]

    on_loop(page, lambda: ask.questions.resize(500))
    block = first_row()
    assert isinstance(block, ft.Container) and isinstance(block.content, ft.Column)
    on_loop(page, lambda: ask.questions.resize(1400))
    table = first_row()
    assert isinstance(table, ft.Column)
    ask.questions.cancel()
    ask.join()
