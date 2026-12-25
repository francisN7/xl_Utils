from pathlib import Path

from xl_utils.ui.state import ToolState


def test_select_files_resets_result_and_message() -> None:
    state = ToolState(
        files=[Path("antigo.xlsx")],
        result={"Sheet1": object()},  # type: ignore[dict-item]
        options={"rows_per_file": "500"},
        message="ok",
        error="falhou",
        running=True,
    )

    state.select_files([Path("novo.xlsx")])

    assert state.files == [Path("novo.xlsx")]
    assert state.result is None
    assert state.options == {"rows_per_file": "500"}
    assert state.message == ""
    assert state.error is None
    assert state.running is False


def test_select_files_discards_the_sheet_selection() -> None:
    state = ToolState(
        files=[Path("antigo.xlsx")],
        sheet_names={Path("antigo.xlsx"): ["Uma"]},
        selected_sheets={Path("antigo.xlsx"): {"Uma"}},
    )

    state.select_files([Path("novo.xlsx")])

    assert state.sheet_names == {}
    assert state.selected_sheets == {}


def test_set_sheet_names_applies_the_default_selection() -> None:
    state = ToolState(files=[Path("a.xlsx")])
    state.set_sheet_names({Path("a.xlsx"): ["Uma", "Outra"]})

    assert state.sheet_names == {Path("a.xlsx"): ["Uma", "Outra"]}
    assert state.selected_sheets == {Path("a.xlsx"): {"Uma", "Outra"}}
    assert state.sheet_count == 2
    assert state.selected_count == 2


def test_set_sheet_names_picks_the_first_sheet_for_many_files() -> None:
    state = ToolState(files=[Path("a.xlsx"), Path("b.xlsx")])
    state.set_sheet_names(
        {
            Path("a.xlsx"): ["Uma", "Outra"],
            Path("b.xlsx"): ["Terceira"],
        }
    )

    assert state.selected_sheets == {
        Path("a.xlsx"): {"Uma"},
        Path("b.xlsx"): {"Terceira"},
    }
    assert state.selected_count == 2
    assert state.sheet_count == 3


def test_set_sheet_names_can_keep_every_sheet_for_many_files() -> None:
    state = ToolState(files=[Path("a.xlsx"), Path("b.xlsx")])
    state.set_sheet_names(
        {
            Path("a.xlsx"): ["Uma", "Outra"],
            Path("b.xlsx"): ["Terceira"],
        },
        all_sheets=True,
    )

    assert state.selected_sheets == {
        Path("a.xlsx"): {"Uma", "Outra"},
        Path("b.xlsx"): {"Terceira"},
    }
    assert state.selected_count == 3


def test_reset_clears_everything() -> None:
    state = ToolState(
        files=[Path("a.xlsx")],
        options={"rows_per_file": "500"},
        message="ok",
    )

    state.reset()

    assert state.files == []
    assert state.result is None
    assert state.options == {}


def test_start_run_clears_what_the_last_run_left() -> None:
    state = ToolState(message="antes", error="falhou", error_detail="trace")
    state.save_items.append(object())  # type: ignore[arg-type]

    state.start_run()

    assert state.running
    assert (state.message, state.error, state.error_detail) == ("", None, None)
    assert state.save_items == []


def test_fail_stops_the_run_with_the_detail() -> None:
    state = ToolState(running=True, message="rodando", error_detail="trace")

    state.fail("formato desconhecido")

    assert not state.running
    assert state.message == ""
    assert state.error == "formato desconhecido"
    assert state.error_detail is None


def test_marks_survive_two_file_changes_before_the_sheets_are_read() -> None:
    kept, added = Path("a.xlsx"), Path("b.xlsx")
    state = ToolState(files=[kept], selected_sheets={kept: {"Outra"}})

    state.select_files([kept, added])
    state.select_files([kept])
    state.set_sheet_names({kept: ["Uma", "Outra"]})

    assert state.selected_sheets == {kept: {"Outra"}}


def test_removed_file_leaves_no_mark_behind() -> None:
    removed, other = Path("a.xlsx"), Path("b.xlsx")
    state = ToolState(files=[removed], selected_sheets={removed: {"Outra"}})

    state.select_files([removed, other])
    state.select_files([other])

    assert state.kept_sheets == {}
