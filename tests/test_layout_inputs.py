"""Painel parado, erros de entrada e troca de arquivos no ToolLayout (S41c)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import flet as ft
import pandas as pd
import pytest

from xl_utils.core.errors import InputError, WorkbookReadError
from xl_utils.core.tools.cut import split_frame_by_parts
from xl_utils.core.tools.sheets import filter_sheets
from xl_utils.ui.components.tool_inputs import IDLE_READY
from xl_utils.ui.components.tool_layout import ToolLayout


class _Page:
    def run_task(self, callback, *args) -> None:
        asyncio.run(callback(*args))


def _run(layout: ToolLayout) -> None:
    layout._page = lambda: _Page()  # type: ignore[method-assign]
    layout.runner._run()


def _book(path: Path, *names: str) -> Path:
    with pd.ExcelWriter(path) as writer:
        for name in names:
            pd.DataFrame({"a": ["1"]}).to_excel(writer, sheet_name=name, index=False)
    return path


def test_long_file_name_takes_at_most_two_lines(tmp_path: Path) -> None:
    source = _book(tmp_path / "relatorio_de_nome_muito_longo.xlsx", "A")
    layout = ToolLayout("Teste", "Teste")

    name = layout.file_input._file_details(source, 10)[0]

    assert (name.max_lines, name.overflow) == (2, ft.TextOverflow.ELLIPSIS)
    assert name.tooltip == source.name


def test_idle_text_does_not_say_ready_for_a_refused_format(tmp_path: Path) -> None:
    """D0: arquivo de formato não identificado não fica “Pronto para executar”."""
    source = tmp_path / "entrada.bin"
    source.write_bytes(b"\x00\x01\x02 nada conhecido")
    layout = ToolLayout("Teste", "Teste")

    layout.file_input.set_files([source])

    assert layout.result.kind == "idle"
    assert layout.result.status != IDLE_READY
    assert "formato" in layout.result.status.lower()


def test_input_error_is_a_value_error_and_read_error_lives_in_core() -> None:
    """D4: erros de entrada do core são tipados; leitura sai das ferramentas."""
    from xl_utils.core.tools import all_str

    assert issubclass(InputError, ValueError)
    assert all_str.WorkbookReadError is WorkbookReadError
    with pytest.raises(InputError):
        filter_sheets({"A": 1}, set())
    with pytest.raises(InputError):
        split_frame_by_parts(pd.DataFrame({"a": [1]}), 0)


def test_internal_value_error_is_not_blamed_on_the_selection(
    xlsx_file: Path,
) -> None:
    """D4: ValueError interno vira falha inesperada; InputError, “Confira”."""

    def internal(*_args) -> None:
        raise ValueError("cannot reindex on an axis with duplicate labels")

    layout = ToolLayout("Teste", "Teste", run_handler=internal)
    layout.state.select_files([xlsx_file])
    _run(layout)
    assert layout.result.status == "Falha inesperada"

    def bad_input(*_args) -> None:
        raise InputError("Selecione ao menos uma aba para executar.")

    layout = ToolLayout("Teste", "Teste", run_handler=bad_input)
    layout.state.select_files([xlsx_file])
    _run(layout)
    assert layout.result.status == "Confira a seleção"


def test_handler_without_result_does_not_stay_running(xlsx_file: Path) -> None:
    """D5: handler que não chama ``result.set_*`` não deixa “Executando...”."""
    layout = ToolLayout("Teste", "Teste", run_handler=lambda *_args: None)
    layout.state.select_files([xlsx_file])

    _run(layout)

    assert layout.result.kind == "error"
    assert not layout.busy.running


def test_labeled_change_clears_old_sheet_failures(tmp_path: Path) -> None:
    """D6: trocar uma entrada rotulada limpa a falha de abas antiga."""
    agenda = _book(tmp_path / "agenda.xlsx", "S1")
    layout = ToolLayout("Rotuladas", "Teste", inputs=("AGENDA", "PROCESSOS"))
    layout.sheet_selector.set_failures(["velho.xlsx: quebrado"])
    layout.inputs._start_sheet_load = lambda: None  # type: ignore[method-assign]

    layout.inputs._labeled_changed("AGENDA", [agenda])

    assert layout.sheet_selector._failures == []


def test_files_change_uses_the_hint(xlsx_file: Path) -> None:
    """D6: a troca de arquivo simples respeita o ``hint`` da ferramenta."""
    layout = ToolLayout("Dica", "Teste", hint=lambda _state, _files: "Dica própria")
    layout.inputs._start_sheet_load = lambda: None  # type: ignore[method-assign]

    layout.inputs._files_changed([xlsx_file])

    assert layout._summary.value == "Dica própria"


def test_choosing_b_keeps_the_sheets_marked_in_a(tmp_path: Path) -> None:
    """D8: escolher o arquivo B não zera as abas marcadas no A."""
    agenda = _book(tmp_path / "agenda.xlsx", "S1", "S2")
    processos = _book(tmp_path / "processos.xlsx", "P1", "P2")
    layout = ToolLayout("Rotuladas", "Teste", inputs=("AGENDA", "PROCESSOS"))

    layout.inputs._labeled_changed("AGENDA", [agenda])
    layout.state.selected_sheets[agenda] = {"S2"}
    layout.inputs._labeled_changed("PROCESSOS", [processos])

    assert layout.state.selected_sheets[agenda] == {"S2"}
    assert layout.state.selected_sheets[processos] == {"P1"}


@pytest.mark.parametrize(
    "order",
    [("AGENDA", "PROCESSOS"), ("PROCESSOS", "AGENDA")],
    ids=["agenda-primeiro", "processos-primeiro"],
)
def test_initial_marking_depends_on_the_attach_order(
    tmp_path: Path, order: tuple[str, str]
) -> None:
    """S47: sem marcar à mão, o 1º mantém todas e o 2º marca só a primeira."""
    books = {
        "AGENDA": _book(tmp_path / "agenda.xlsx", "S1", "S2"),
        "PROCESSOS": _book(tmp_path / "processos.xlsx", "P1", "P2"),
    }
    names = {"AGENDA": ["S1", "S2"], "PROCESSOS": ["P1", "P2"]}
    layout = ToolLayout("Rotuladas", "Teste", inputs=("AGENDA", "PROCESSOS"))
    first, second = order

    layout.inputs._labeled_changed(first, [books[first]])
    layout.inputs._labeled_changed(second, [books[second]])

    assert layout.state.selected_sheets[books[first]] == set(names[first])
    assert layout.state.selected_sheets[books[second]] == {names[second][0]}

    layout.inputs._labeled_changed(first, [])

    assert layout.state.selected_sheets == {books[second]: {names[second][0]}}


def test_removing_the_last_optional_input_goes_back_to_waiting(tmp_path: Path) -> None:
    """S67: entradas todas opcionais não ficam “Pronto” sem arquivo nenhum."""
    agenda = _book(tmp_path / "agenda.xlsx", "S1")
    layout = ToolLayout(
        "Opcionais",
        "Teste",
        inputs=("AGENDA", "PROCESSOS"),
        ready=lambda _state, _files: True,
    )
    layout.inputs._start_sheet_load = lambda: None  # type: ignore[method-assign]

    layout.inputs._labeled_changed("AGENDA", [agenda])
    assert layout.inputs.ready()

    layout.inputs._labeled_changed("AGENDA", [])

    assert not layout.inputs.ready()
    assert layout._run_button.disabled
    assert layout.result.status != IDLE_READY
