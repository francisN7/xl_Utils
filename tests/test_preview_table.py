import flet as ft
import pandas as pd

from xl_utils.ui.components.preview_table import (
    CELL_MAX_CHARS,
    CELL_MAX_WIDTH,
    PreviewTable,
    _cell,
)

LONG = "Descrição muito longa de um processo fictício " * 4


def _table(frame: pd.DataFrame) -> ft.DataTable:
    return PreviewTable()._build_table(frame)


def _text_of(control: ft.Control) -> ft.Text:
    return control.content if isinstance(control, ft.Container) else control


def test_long_cell_is_limited_ends_in_ellipsis_and_has_tooltip() -> None:
    table = _table(pd.DataFrame({"DESCRICAO": [LONG]}))
    cell = table.rows[0].cells[0]
    text = _text_of(cell.content)

    assert isinstance(cell.content, ft.Container)
    assert cell.content.width == CELL_MAX_WIDTH
    assert text.value == LONG
    assert text.max_lines == 1
    assert text.overflow == ft.TextOverflow.ELLIPSIS
    assert text.tooltip == LONG


def test_short_cell_stays_intact_without_tooltip() -> None:
    table = _table(pd.DataFrame({"ID": ["A1"]}))
    cell = table.rows[0].cells[0]

    assert isinstance(cell.content, ft.Text)
    assert cell.content.value == "A1"
    assert cell.content.tooltip is None


def test_cell_with_line_break_shows_full_text_in_tooltip() -> None:
    value = "linha 1\nlinha 2"
    table = _table(pd.DataFrame({"OBS": [value]}))
    cell = table.rows[0].cells[0]

    assert _text_of(cell.content).max_lines == 1
    assert _text_of(cell.content).tooltip == value


def test_long_header_is_limited_with_tooltip() -> None:
    header = "C" * (CELL_MAX_CHARS + 10)
    table = _table(pd.DataFrame({header: ["x"], "ID": ["y"]}))
    long_col, short_col = table.columns

    assert isinstance(long_col.label, ft.Container)
    assert long_col.label.width == CELL_MAX_WIDTH
    assert _text_of(long_col.label).overflow == ft.TextOverflow.ELLIPSIS
    assert _text_of(long_col.label).tooltip == header
    assert short_col.label.tooltip is None


def test_cell_value_conversion_is_unchanged() -> None:
    assert _cell(float("nan")) == ""
    assert _cell(None) == ""
    assert _cell(12) == "12"
    assert _cell(LONG) == LONG


def test_preview_does_not_change_the_frame() -> None:
    frame = pd.DataFrame({"DESCRICAO": [LONG, None], "ID": [1, 2]})
    before = frame.copy()

    PreviewTable().set_frames({"Planilha1": frame})

    pd.testing.assert_frame_equal(frame, before)
