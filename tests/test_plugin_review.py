"""Regra da tela de revisão: filtro, busca, páginas, seleção, lote e resposta."""

from __future__ import annotations

import pandas as pd
import pytest

from xl_utils.core.plugins.review import ALL_ROWS, PAGE_SIZE, ReviewState, RowFilter
from xl_utils.core.plugins.screens import Column, ReviewScreen, check_answer

ACTIONS = ("Aceitar", "Revisar", "Ignorar")
COLUMNS = (
    Column("original", "Original"),
    Column("nome", "Nome", editable=True),
    Column("acao", "Ação", "choice", editable=True, choices=ACTIONS),
)
PENDING = RowFilter("choice", "Revisar")


def screen(count: int = 3, **changes: object) -> ReviewScreen:
    rows = tuple(
        {
            "original": pd.NA if i == 0 else f"JOSÉ {i}",
            "nome": "" if i == 1 else f"José {i}",
            "acao": "Revisar" if i % 3 == 2 else "Aceitar",
        }
        for i in range(count)
    )
    options: dict = {"pending": ("acao", "Revisar")} | changes
    return ReviewScreen("Revisão", COLUMNS, rows, **options)


def test_opens_on_the_pending_rows_and_falls_back_to_all() -> None:
    assert ReviewState(screen()).visible == (2,)
    assert ReviewState(screen(2)).filter == ALL_ROWS
    assert ReviewState(screen(pending=None)).filter == ALL_ROWS


def test_filters_and_counts_cover_the_whole_screen() -> None:
    state = ReviewState(screen(6))
    state.set_value(0, "nome", "Outro")
    state.search("nada disso")
    assert state.count(PENDING) == 2
    assert state.count(RowFilter("empty")) == 1
    assert state.count(RowFilter("edited")) == 1
    assert state.count(ALL_ROWS) == 6


def test_search_ignores_accent_and_case_and_follows_edits() -> None:
    state = ReviewState(screen(pending=None))
    state.search("jose 2")
    assert state.visible == (2,)
    state.set_value(2, "nome", "Márcia")
    state.search("MARCIA")
    assert state.visible == (2,)


def test_editing_keeps_the_row_in_view_until_refresh() -> None:
    state = ReviewState(screen())
    state.set_value(2, "acao", "Aceitar")
    assert state.page_rows == (2,)
    state.refresh()
    assert state.page_rows == ()


def test_undoing_by_hand_clears_the_edit() -> None:
    state = ReviewState(screen())
    state.set_value(2, "nome", "Outro")
    assert state.has_edits and state.is_edited(2)
    state.set_value(2, "nome", "José 2")
    assert not state.has_edits and not state.is_edited(2)


def test_read_only_column_cannot_be_edited() -> None:
    with pytest.raises(ValueError):
        ReviewState(screen()).set_value(0, "original", "x")


def test_pages_hold_fifty_rows_and_go_to_stays_in_range() -> None:
    state = ReviewState(screen(120, pending=None))
    assert state.page_count == 3
    assert state.page_rows == tuple(range(PAGE_SIZE))
    state.go_to(9)
    assert state.page == 2 and len(state.page_rows) == 20
    state.search("jose 11")
    assert state.page == 0


def test_batch_reaches_selected_rows_outside_the_view() -> None:
    state = ReviewState(screen(120, pending=None))
    state.select(0, True)
    state.select(110, True)
    state.search("jose 5")
    state.apply_to_selected("Ignorar")
    assert state.value(0, "acao") == state.value(110, "acao") == "Ignorar"
    assert not state.selected


def test_batch_needs_an_action_column_and_a_known_choice() -> None:
    with pytest.raises(ValueError):
        ReviewState(screen()).apply_to_selected("Outra")
    plain = ReviewScreen("Revisão", (Column("nome", "Nome"),), ({"nome": "a"},))
    state = ReviewState(plain)
    assert state.action_column is None
    state.select(0, True)
    state.select_visible()
    assert not state.selected
    with pytest.raises(ValueError):
        ReviewState(plain).apply_to_selected("Aceitar")


def test_select_visible_adds_every_filtered_page_and_can_be_cleared() -> None:
    state = ReviewState(screen(200, pending=None))
    state.select(0, True)
    state.search("jose 1")
    assert state.page_count > 1
    state.select_visible()
    assert state.selected == {0, *state.visible}
    state.clear_selection()
    assert not state.selected


def test_action_column_is_the_first_editable_choice_without_pending() -> None:
    assert ReviewState(screen(pending=None)).action_column == COLUMNS[2]


def test_answer_has_every_row_in_order_with_only_the_edits() -> None:
    review = screen()
    state = ReviewState(review)
    state.set_value(2, "acao", "Ignorar")
    answer = state.answer()
    check_answer(review, answer)
    assert [row["acao"] for row in answer.rows] == ["Aceitar", "Aceitar", "Ignorar"]
    assert answer.rows[0]["original"] is pd.NA
