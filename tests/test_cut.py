from pathlib import Path

import pandas as pd
import pytest

from xl_utils.controllers.cut import run_cut, sheet_columns
from xl_utils.core.io import read_workbook
from xl_utils.core.paths import safe_file_part
from xl_utils.core.save import save_to_output
from xl_utils.core.tools.cut import (
    split_frame,
    split_frame_by_parts,
    split_workbook,
    split_workbook_by_parts,
)
from xl_utils.core.tools.sort import SortKey, SortKind
from xl_utils.shared.progress import CancelToken, NullReporter
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.pages.cut import options as cut_options
from xl_utils.ui.pages.cut import run as run_cut_page
from xl_utils.ui.state import ToolState


def _frame(rows: int, column: str = "numero") -> pd.DataFrame:
    return pd.DataFrame({column: [f"{number:04d}" for number in range(1, rows + 1)]})


def test_split_frame_exact_multiple() -> None:
    parts = split_frame(_frame(6), 3)

    assert [len(part) for part in parts] == [3, 3]
    assert [value for part in parts for value in part["numero"]] == [
        "0001",
        "0002",
        "0003",
        "0004",
        "0005",
        "0006",
    ]


def test_split_frame_keeps_the_remainder() -> None:
    parts = split_frame(_frame(7), 3)

    assert [len(part) for part in parts] == [3, 3, 1]
    assert parts[-1]["numero"].tolist() == ["0007"]


def test_split_frame_with_rows_above_total_returns_one_part() -> None:
    parts = split_frame(_frame(2), 10)

    assert len(parts) == 1
    assert parts[0]["numero"].tolist() == ["0001", "0002"]


def test_split_frame_of_empty_frame_returns_one_empty_part() -> None:
    parts = split_frame(_frame(0), 10)

    assert len(parts) == 1
    assert parts[0].empty
    assert list(parts[0].columns) == ["numero"]


@pytest.mark.parametrize("rows", [0, -1])
def test_split_frame_rejects_non_positive_rows(rows: int) -> None:
    with pytest.raises(ValueError, match="maior que zero"):
        split_frame(_frame(3), rows)


def test_split_workbook_cuts_every_sheet() -> None:
    parts = split_workbook({"Uma": _frame(5), "Outra": _frame(2)}, 2)

    assert list(parts) == ["Uma", "Outra"]
    assert [len(part) for part in parts["Uma"]] == [2, 2, 1]
    assert [len(part) for part in parts["Outra"]] == [2]


def test_split_frame_by_parts_balances_the_remainder() -> None:
    parts = split_frame_by_parts(_frame(10), 3)

    assert [len(part) for part in parts] == [4, 3, 3]
    assert [value for part in parts for value in part["numero"]] == _frame(10)[
        "numero"
    ].tolist()


def test_split_frame_by_parts_returns_exactly_the_requested_count() -> None:
    parts = split_frame_by_parts(_frame(10), 4)

    assert [len(part) for part in parts] == [3, 3, 2, 2]


def test_split_frame_by_parts_caps_at_the_number_of_rows() -> None:
    parts = split_frame_by_parts(_frame(3), 10)

    assert [len(part) for part in parts] == [1, 1, 1]


def test_split_frame_by_parts_of_empty_frame_returns_one_empty_part() -> None:
    parts = split_frame_by_parts(_frame(0), 4)

    assert len(parts) == 1
    assert parts[0].empty


@pytest.mark.parametrize("parts", [0, -1])
def test_split_frame_by_parts_rejects_non_positive_parts(parts: int) -> None:
    with pytest.raises(ValueError, match="maior que zero"):
        split_frame_by_parts(_frame(3), parts)


def test_split_workbook_by_parts_applies_the_count_per_sheet() -> None:
    parts = split_workbook_by_parts({"Uma": _frame(5), "Outra": _frame(2)}, 2)

    assert list(parts) == ["Uma", "Outra"]
    assert [len(part) for part in parts["Uma"]] == [3, 2]
    assert [len(part) for part in parts["Outra"]] == [1, 1]


def test_safe_file_part_replaces_invalid_characters() -> None:
    assert safe_file_part('a/b:c*"d') == "a_b_c__d"
    assert safe_file_part("   ") == "Aba"


def test_run_cut_prepares_parts_and_keeps_the_source(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(2500).to_excel(source, index=False)
    before = source.read_bytes()

    outcome = run_cut(source, 1000)

    assert source.read_bytes() == before
    assert outcome.files == 3
    assert outcome.rows == 2500
    assert outcome.suggested_names == [
        "entrada_Recorte_001.xlsx",
        "entrada_Recorte_002.xlsx",
        "entrada_Recorte_003.xlsx",
    ]
    assert outcome.preview["Sheet1"]["numero"].tolist()[:2] == [
        "0001",
        "0002",
    ]
    assert not (tmp_path / "output").exists()

    outputs = save_to_output(outcome.items)
    lengths = []
    values = []
    for output in outputs:
        frame = next(iter(read_workbook(output, dtype=str).values()))
        lengths.append(len(frame))
        values.extend(frame["numero"].tolist())

    assert lengths == [1000, 1000, 500]
    assert values == _frame(2500)["numero"].tolist()
    assert any("Arquivos prontos: 3" in line for line in outcome.log)


def test_run_cut_names_parts_by_sheet_when_there_are_many(
    tmp_path: Path,
) -> None:
    source = tmp_path / "entrada.xlsx"
    with pd.ExcelWriter(source) as writer:
        _frame(3).to_excel(writer, sheet_name="Uma", index=False)
        _frame(3).to_excel(writer, sheet_name="Outra", index=False)

    outcome = run_cut(source, 2)

    assert outcome.suggested_names == [
        "entrada_Uma_Recorte_001.xlsx",
        "entrada_Uma_Recorte_002.xlsx",
        "entrada_Outra_Recorte_001.xlsx",
        "entrada_Outra_Recorte_002.xlsx",
    ]


def test_run_cut_processes_only_the_selected_sheet(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    with pd.ExcelWriter(source) as writer:
        _frame(3).to_excel(writer, sheet_name="Uma", index=False)
        _frame(3).to_excel(writer, sheet_name="Outra", index=False)

    outcome = run_cut(source, 2, selected={"Outra"})

    assert outcome.rows == 3
    assert outcome.suggested_names == [
        "entrada_Recorte_001.xlsx",
        "entrada_Recorte_002.xlsx",
    ]
    outputs = save_to_output(outcome.items)
    assert list(read_workbook(outputs[0], dtype=str)) == ["Outra"]


def test_run_cut_names_parts_by_sheet_for_many_selected(
    tmp_path: Path,
) -> None:
    source = tmp_path / "entrada.xlsx"
    with pd.ExcelWriter(source) as writer:
        _frame(2).to_excel(writer, sheet_name="Uma", index=False)
        _frame(2).to_excel(writer, sheet_name="Outra", index=False)

    outcome = run_cut(source, 1, selected={"Uma", "Outra"})

    assert outcome.suggested_names == [
        "entrada_Uma_Recorte_001.xlsx",
        "entrada_Uma_Recorte_002.xlsx",
        "entrada_Outra_Recorte_001.xlsx",
        "entrada_Outra_Recorte_002.xlsx",
    ]


def test_run_cut_rejects_an_empty_selection(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(3).to_excel(source, index=False)

    with pytest.raises(ValueError, match="ao menos uma aba"):
        run_cut(source, 2, selected=set())


def test_run_cut_with_rows_above_total_writes_one_file(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(5).to_excel(source, index=False)

    outcome = run_cut(source, 10)

    assert outcome.files == 1
    saved = next(
        iter(read_workbook(save_to_output(outcome.items)[0], dtype=str).values())
    )
    assert saved["numero"].tolist() == _frame(5)["numero"].tolist()


def test_run_cut_with_empty_sheet_writes_one_empty_file(
    tmp_path: Path,
) -> None:
    source = tmp_path / "vazia.xlsx"
    pd.DataFrame({"numero": []}).to_excel(source, index=False)

    outcome = run_cut(source, 10)

    assert outcome.files == 1
    saved = next(
        iter(read_workbook(save_to_output(outcome.items)[0], dtype=str).values())
    )
    assert saved.empty
    assert list(saved.columns) == ["numero"]


def test_run_cut_rejects_invalid_rows_without_creating_output(
    tmp_path: Path,
) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(5).to_excel(source, index=False)

    with pytest.raises(ValueError, match="maior que zero"):
        run_cut(source, 0)

    assert not (tmp_path / "output").exists()


def test_run_cut_does_not_overwrite_existing_files(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(3).to_excel(source, index=False)

    first = run_cut(source, 2)
    second = run_cut(source, 2)
    first_paths = save_to_output(first.items)
    second_paths = save_to_output(second.items)

    assert first_paths[0] != second_paths[0]
    assert all(path.is_file() for path in first_paths + second_paths)


def test_run_cut_by_parts_applies_the_count_per_sheet(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    with pd.ExcelWriter(source) as writer:
        _frame(5).to_excel(writer, sheet_name="Uma", index=False)
        _frame(2).to_excel(writer, sheet_name="Outra", index=False)

    outcome = run_cut(source, parts=2)

    assert outcome.files == 4
    assert outcome.suggested_names == [
        "entrada_Uma_Recorte_001.xlsx",
        "entrada_Uma_Recorte_002.xlsx",
        "entrada_Outra_Recorte_001.xlsx",
        "entrada_Outra_Recorte_002.xlsx",
    ]
    lengths = []
    for output in save_to_output(outcome.items):
        frame = next(iter(read_workbook(output, dtype=str).values()))
        lengths.append(len(frame))
    assert lengths == [3, 2, 1, 1]
    assert any("Arquivos por aba: 2" in line for line in outcome.log)


def test_run_cut_by_parts_caps_the_count_at_the_rows(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(3).to_excel(source, index=False)

    outcome = run_cut(source, parts=10)

    assert outcome.files == 3
    assert outcome.suggested_names == [
        "entrada_Recorte_001.xlsx",
        "entrada_Recorte_002.xlsx",
        "entrada_Recorte_003.xlsx",
    ]


def test_run_cut_rejects_both_modes(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(3).to_excel(source, index=False)

    with pytest.raises(ValueError, match="só linhas por arquivo ou quantidade"):
        run_cut(source, 2, parts=2)


def test_run_cut_rejects_no_mode(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(3).to_excel(source, index=False)

    with pytest.raises(ValueError, match="Informe linhas por arquivo"):
        run_cut(source)


def _sales() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Data": ["02/01/2024", "01/01/2024", "sem data", "01/01/2024", ""],
            "Valor": ["5", "1.000,00", "7", "2,5", "1"],
            "Id": ["a", "b", "c", "d", "e"],
        }
    )


SALES_KEYS = [
    SortKey("Data", SortKind.DATE_BR),
    SortKey("Valor", SortKind.NUMBER, descending=True),
]


def test_run_cut_sorts_before_cutting_by_rows(tmp_path: Path) -> None:
    source = tmp_path / "vendas.xlsx"
    _sales().to_excel(source, index=False)

    outcome = run_cut(source, 2, sort_plan={"Sheet1": SALES_KEYS})

    ids = []
    for output in save_to_output(outcome.items):
        frame = next(iter(read_workbook(output, dtype=str).values()))
        ids.extend(frame["Id"].tolist())
        if "b" in frame["Id"].tolist():
            assert frame["Valor"].tolist()[0] == "1.000,00"
    assert ids == ["b", "d", "a", "c", "e"]
    assert outcome.empty == 1
    assert outcome.unconverted == 1
    assert any("Aba Sheet1 ordenada por: Data" in line for line in outcome.log)
    assert any("1 vazio(s) e 1 não convertido(s)" in line for line in outcome.log)


def test_run_cut_sorts_only_the_sheets_in_the_plan(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    with pd.ExcelWriter(source) as writer:
        _sales().to_excel(writer, sheet_name="Vendas", index=False)
        _frame(3).iloc[::-1].to_excel(writer, sheet_name="Outra", index=False)

    outcome = run_cut(
        source,
        parts=1,
        sort_plan={"Vendas": [SortKey("Id", descending=True)], "Outra": []},
    )

    assert outcome.parts["Vendas"][0]["Id"].tolist() == ["e", "d", "c", "b", "a"]
    assert outcome.parts["Outra"][0]["numero"].tolist() == ["0003", "0002", "0001"]


def test_run_cut_warns_about_missing_sort_columns(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(3).to_excel(source, index=False)

    outcome = run_cut(source, 10, sort_plan={"Sheet1": [SortKey("Sumiu")]})

    assert outcome.parts["Sheet1"][0]["numero"].tolist() == ["0001", "0002", "0003"]
    assert any("não encontrada(s)" in line and "Sumiu" in line for line in outcome.log)


def test_sheet_columns_lists_the_selected_sheets(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    with pd.ExcelWriter(source) as writer:
        _sales().to_excel(writer, sheet_name="Vendas", index=False)
        _frame(1).to_excel(writer, sheet_name="Outra", index=False)

    assert sheet_columns([(source, {"Vendas"})]) == {
        (source, "Vendas"): ["Data", "Valor", "Id"]
    }


def test_page_options_switch_between_the_two_modes() -> None:
    state = ToolState()

    page = cut_options(state)

    mode = page._mode
    rows = page._rows_field
    parts = page._parts_field
    assert mode.value == "rows"
    assert rows.visible
    assert not parts.visible

    mode.value = "parts"
    mode.on_select(None)

    assert parts.visible
    assert not rows.visible


def test_page_runs_the_cut_by_parts(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(5).to_excel(source, index=False)
    state = ToolState(files=[source])
    panel = ResultPanel()

    _choose_parts(cut_options(state), "3")
    run_cut_page(state, panel, NullReporter(), CancelToken())

    assert panel.kind == "ready"
    assert len(state.save_items) == 3
    assert state.message == "1 arquivo(s), 3 arquivo(s) gerado(s), 5 linha(s)"


def test_page_rejects_zero_parts(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    _frame(5).to_excel(source, index=False)
    state = ToolState(files=[source])
    panel = ResultPanel()

    _choose_parts(cut_options(state), "0")

    with pytest.raises(ValueError, match="quantidade de arquivos por aba"):
        run_cut_page(state, panel, NullReporter(), CancelToken())


def _choose_parts(page, value: str) -> None:
    """Escolhe "Arquivos por aba" como o usuário: controle e evento."""
    page._mode.value = "parts"
    page._mode.on_select(None)
    page._parts_field.value = value
    page._parts_field.on_change(None)


def _two_sheets(tmp_path: Path) -> Path:
    source = tmp_path / "entrada.xlsx"
    with pd.ExcelWriter(source) as writer:
        _sales().to_excel(writer, sheet_name="Vendas", index=False)
        pd.DataFrame({"Id": ["z", "y"], "Outro": ["1", "2"]}).to_excel(
            writer, sheet_name="Clientes", index=False
        )
    return source


def _loaded_state(source: Path) -> ToolState:
    state = ToolState(files=[source])
    state.set_sheet_names({source: ["Vendas", "Clientes"]}, all_sheets=True)
    return state


def test_sort_block_follows_the_checkbox(tmp_path: Path) -> None:
    state = _loaded_state(_two_sheets(tmp_path))
    panel = cut_options(state)

    assert not panel._sort_block.visible
    panel._enabled.value = True
    panel._enabled.on_change(None)

    assert panel._sort_block.visible
    assert [option.text for option in panel._sheet.options] == ["Vendas", "Clientes"]
    columns = [option.key for option in panel._rows[0].column.options]
    assert columns[1:] == ["Data", "Valor", "Id"]


def test_each_sheet_keeps_its_own_priorities(tmp_path: Path) -> None:
    source = _two_sheets(tmp_path)
    state = _loaded_state(source)
    panel = cut_options(state)

    first = panel._rows[0]
    first.column.value = "Data"
    first.kind.value = SortKind.DATE_BR.value
    first.direction.value = "desc"
    first.column.on_select(None)
    panel._sheet.value = "1"
    panel._sheet.on_select(None)

    assert first.column.value == "__nenhuma__"
    assert [option.key for option in first.column.options][1:] == ["Id", "Outro"]
    first.column.value = "Id"
    first.column.on_select(None)
    panel._sheet.value = "0"
    panel._sheet.on_select(None)

    assert first.column.value == "Data"
    assert first.direction.value == "desc"
    assert state.options["sort_plan"] == {
        (source, "Vendas"): [SortKey("Data", SortKind.DATE_BR, descending=True)],
        (source, "Clientes"): [SortKey("Id")],
    }


def test_copy_applies_the_order_by_column_name(tmp_path: Path) -> None:
    source = _two_sheets(tmp_path)
    state = _loaded_state(source)
    panel = cut_options(state)

    panel._rows[0].column.value = "Valor"
    panel._rows[0].column.on_select(None)
    panel._rows[1].column.value = "Id"
    panel._rows[1].column.on_select(None)
    panel._copy.on_click(None)

    assert state.options["sort_plan"][(source, "Clientes")] == [SortKey("Id")]
    assert "Clientes" in panel._sort_hint.value


def test_refresh_drops_sheets_that_left_the_selection(tmp_path: Path) -> None:
    source = _two_sheets(tmp_path)
    state = _loaded_state(source)
    panel = cut_options(state)
    panel._sheet.value = "1"
    panel._sheet.on_select(None)
    panel._rows[0].column.value = "Id"
    panel._rows[0].column.on_select(None)

    state.selected_sheets = {source: {"Vendas"}}
    panel.refresh()

    assert state.options["sort_plan"] == {}
    assert [option.text for option in panel._sheet.options] == ["Vendas"]
    assert panel._rows[0].column.value == "__nenhuma__"


def test_refresh_waits_for_the_sheets(tmp_path: Path) -> None:
    state = ToolState(files=[_two_sheets(tmp_path)])

    panel = cut_options(state)

    assert panel._sort_hint.value == "Lendo as abas..."
    assert not panel._sheet.visible


def test_page_sorts_and_reports_the_rows_left_at_the_end(tmp_path: Path) -> None:
    source = _two_sheets(tmp_path)
    state = _loaded_state(source)
    state.selected_sheets = {source: {"Vendas"}}
    panel = cut_options(state)
    result = ResultPanel()
    panel._enabled.value = True
    panel._enabled.on_change(None)
    panel._rows[0].column.value = "Data"
    panel._rows[0].kind.value = SortKind.DATE_BR.value
    panel._rows[0].column.on_select(None)

    run_cut_page(state, result, NullReporter(), CancelToken())

    preview = next(iter(state.result.values()))
    assert preview["Id"].tolist() == ["b", "d", "a", "c", "e"]
    assert "1 vazio(s) e 1 não convertido(s) no fim" in result._detail.value


def test_page_ignores_the_order_when_unchecked(tmp_path: Path) -> None:
    source = _two_sheets(tmp_path)
    state = _loaded_state(source)
    state.selected_sheets = {source: {"Vendas"}}
    panel = cut_options(state)
    panel._rows[0].column.value = "Id"
    panel._rows[0].column.on_select(None)
    panel._rows[0].direction.value = "desc"
    panel._rows[0].direction.on_select(None)

    run_cut_page(state, ResultPanel(), NullReporter(), CancelToken())

    preview = next(iter(state.result.values()))
    assert preview["Id"].tolist() == ["a", "b", "c", "d", "e"]
