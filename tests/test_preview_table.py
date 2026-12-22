from types import SimpleNamespace

import flet as ft
import pandas as pd

from xl_utils.core.text import cell_text
from xl_utils.ui import theme
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.components.preview_table import (
    CELL_MAX_CHARS,
    CELL_MAX_WIDTH,
    MAX_ROWS,
    PreviewTable,
)
from xl_utils.ui.components.tool_layout import ToolLayout
from xl_utils.ui.pages.merge import MergeOptions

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
    assert cell_text(float("nan")) == ""
    assert cell_text(None) == ""
    assert cell_text(12) == "12"
    assert cell_text(LONG) == LONG


def test_preview_does_not_change_the_frame() -> None:
    frame = pd.DataFrame({"DESCRICAO": [LONG, None], "ID": [1, 2]})
    before = frame.copy()

    PreviewTable().set_frames({"Planilha1": frame})

    pd.testing.assert_frame_equal(frame, before)


def _frames() -> dict[str, pd.DataFrame]:
    return {
        "Planilha1": pd.DataFrame({"ID": list(range(20))}),
        "Outra": pd.DataFrame({"COD": ["x", "y"]}),
    }


def _shown(body: ft.Container) -> ft.DataTable:
    return body.content.controls[0].controls[0]


def _expandable() -> tuple[PreviewTable, OverlayHost]:
    preview = PreviewTable()
    overlay = OverlayHost()
    preview.set_overlay(overlay)
    preview.set_frames(_frames())
    return preview, overlay


def test_preview_shows_only_the_first_15_rows() -> None:
    frame = pd.DataFrame({"ID": list(range(20))})
    preview = PreviewTable()

    preview.set_frame(frame)

    assert MAX_ROWS == 15
    assert len(_shown(preview._body).rows) == 15
    assert len(frame) == 20


def test_expand_button_needs_frames_and_an_overlay() -> None:
    plain = PreviewTable()
    plain.set_frames(_frames())
    assert not plain._expand_button.visible

    preview = PreviewTable()
    overlay = OverlayHost()
    preview.set_overlay(overlay)
    assert not preview._expand_button.visible

    preview.set_frames(_frames())
    assert preview._expand_button.visible
    assert overlay._slot.content is preview._full_panel


def test_expand_and_restore_move_the_same_table() -> None:
    preview, overlay = _expandable()
    table = preview._body.content

    preview.expand()
    assert preview.expanded
    assert overlay.control.visible
    assert preview._full_body.content is table
    assert preview._body.content is None

    preview.restore()
    assert not preview.expanded
    assert not overlay.control.visible
    assert preview._body.content is table
    assert preview._full_body.content is None


def test_sheet_chosen_in_fullscreen_survives_the_return() -> None:
    preview, _overlay = _expandable()
    preview.expand()

    preview._full_sheet.value = "Outra"
    preview._sheet_changed(SimpleNamespace(control=preview._full_sheet))
    preview.restore()

    assert preview._sheet.value == "Outra"
    assert _shown(preview._body).columns[0].label.value == "COD"


def test_sheet_chosen_in_the_card_carries_into_fullscreen() -> None:
    preview, _overlay = _expandable()

    preview._sheet.value = "Outra"
    preview._sheet_changed(SimpleNamespace(control=preview._sheet))
    preview.expand()

    assert preview._full_sheet.value == "Outra"
    assert _shown(preview._full_body).columns[0].label.value == "COD"


def test_clearing_frames_leaves_fullscreen() -> None:
    preview, overlay = _expandable()
    preview.expand()

    preview.set_frames(None)

    assert not preview.expanded
    assert not overlay.control.visible
    assert not preview._expand_button.visible


def test_layout_gives_the_preview_its_own_overlay() -> None:
    layout = ToolLayout(
        "Mesclar",
        "Teste",
        options=lambda state, overlay: MergeOptions(state, overlay),
    )
    preview = layout.result.preview

    assert len(layout.control.controls) == 4  # página, opções, prévia e pergunta
    assert layout._preview_overlay is not layout._overlay
    assert isinstance(layout._overlay._slot.content, ft.Container)
    assert layout._overlay._slot.content is not preview._full_panel
    assert layout._preview_overlay._slot.content is preview._full_panel


def test_fullscreen_header_keeps_restore_clear_of_the_top_menu() -> None:
    preview = PreviewTable()
    header = preview._full_panel.content.controls[0]

    assert header.padding.right == theme.TOP_MENU_RESERVE
    assert preview._restore_button in header.content.controls
