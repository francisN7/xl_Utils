"""Empilhamento em janela estreita: troca, ida e volta e o que nasce depois."""

from pathlib import Path

import flet as ft

from xl_utils.ui import responsive
from xl_utils.ui.components import plugin_cards, tool_cards
from xl_utils.ui.components.sheet_selector import SheetSelector
from xl_utils.ui.components.tool_layout import ToolLayout
from xl_utils.ui.state import ToolState


def _noop(*_args: object) -> None: ...


def _sides(row: ft.Row) -> list[tuple[object, object, object]]:
    return [(side.expand, side.width, side.scroll) for side in row.controls]


def test_only_a_mode_change_calls_apply() -> None:
    calls: list[bool] = []
    row = responsive.register(ft.Row(), 700, lambda _row, narrow: calls.append(narrow))

    assert not responsive.set_width(1200)
    assert responsive.set_width(699)
    assert not responsive.set_width(375)
    assert responsive.set_width(700)
    assert calls == [False, True, False]
    assert row is not None


def test_split_stacks_and_comes_back_with_the_same_controls() -> None:
    row = tool_cards.split(ft.Text("a"), ft.Text("b"))
    children = list(row.controls)
    wide = _sides(row)

    responsive.set_width(375)
    assert row.wrap
    assert row.scroll is ft.ScrollMode.HIDDEN
    assert _sides(row) == [(None, responsive.FULL_WIDTH, None)] * 2

    responsive.set_width(1200)
    assert not row.wrap
    assert row.scroll is None
    assert _sides(row) == wide
    assert row.controls == children


def test_split_built_in_a_narrow_window_is_born_stacked() -> None:
    responsive.set_width(375)

    assert tool_cards.split(ft.Text("a"), ft.Text("b")).wrap


def test_action_bar_puts_each_button_on_its_own_line() -> None:
    layout = ToolLayout("Título", "Descrição")
    summary = layout._summary

    responsive.set_width(375)
    assert summary.expand is None
    assert summary.max_lines is None
    assert summary.overflow is ft.TextOverflow.CLIP
    assert summary.width == layout._run_button.width == responsive.FULL_WIDTH
    assert layout._cancel_button.width == responsive.FULL_WIDTH

    responsive.set_width(1200)
    assert summary.expand is True
    assert summary.max_lines == 1
    assert summary.overflow is ft.TextOverflow.ELLIPSIS
    assert summary.width is layout._run_button.width is None


def _invalid_row() -> ft.Row:
    card = plugin_cards.invalid_card(
        Path("quebrado"),
        "manifest",
        "ausente",
        has_data=False,
        status=None,
        on_folder=_noop,
        on_save=_noop,
        on_remove=_noop,
    )
    return card.content.controls[0]


def test_plugin_card_hides_the_icon_below_801() -> None:
    row = _invalid_row()
    icon, text = row.controls[:2]

    responsive.set_width(800)
    assert row.wrap and not icon.visible
    assert (text.expand, text.width) == (None, responsive.FULL_WIDTH)

    responsive.set_width(801)
    assert not row.wrap and icon.visible
    assert (text.expand, text.width) == (True, None)


def test_plugin_card_built_in_a_narrow_window_is_born_stacked() -> None:
    responsive.set_width(600)

    assert _invalid_row().wrap


def test_sheet_actions_fit_one_line_in_a_narrow_window() -> None:
    selector = SheetSelector(ToolState())
    row = selector.control.content.controls[0]
    buttons = row.controls[2:]

    responsive.set_width(699)
    assert row.spacing == 4
    assert [button.width for button in buttons] == [56, 60]
    assert row.wrap

    responsive.set_width(700)
    assert row.spacing == 8
    assert [button.width for button in buttons] == [None, None]
