from pathlib import Path

import pandas as pd
import pytest

from xl_utils.controllers.cnj import run_cnj
from xl_utils.core.io import read_workbook
from xl_utils.core.save import save_chosen, save_to_output
from xl_utils.core.tools.cnj import (
    collect_cnjs,
    collect_pdf_pages,
    count_cnjs,
    extract_cnjs,
    extract_cnjs_wrapped,
    extract_near_cnjs,
    normalize_cnj,
    summarize_cnjs,
)
from xl_utils.shared.progress import ProgressReporter

FIRST = "0001234-56.2024.8.26.0100"
FIRST_DIGITS = "00012345620248260100"
SECOND = "0009999-99.2024.8.26.0100"

_DIRTY = [
    "0001234 56 2024 8 26 0100",
    "0001234-56.2024.\n8.26.0100",
    "0001234–56.2024.8.26.0100",
    "0001234\u201156.2024.8.26.0100",
    "0001234\u200b-56.2024.8.26.0100",
    "0001234\u00a056.2024.8.26.0100",
    "0001234/56.2024.8.26.0100",
]


def test_extract_cnjs_finds_both_formats_in_a_sentence() -> None:
    text = f"Processo {FIRST}, protocolo {FIRST_DIGITS}."

    assert extract_cnjs(text) == [FIRST, FIRST_DIGITS]


def test_extract_cnjs_ignores_longer_numbers_and_cpf() -> None:
    assert extract_cnjs("123456789012345678901") == []
    assert extract_cnjs("CPF 123.456.789-00") == []


@pytest.mark.parametrize("text", _DIRTY)
def test_extract_cnjs_accepts_dirty_separators(text: str) -> None:
    assert [normalize_cnj(value) for value in extract_cnjs(text)] == [FIRST]


@pytest.mark.parametrize("text", _DIRTY)
def test_normalize_cnj_accepts_dirty_separators(text: str) -> None:
    assert normalize_cnj(text) == FIRST


def test_extract_cnjs_keeps_invalid_check_digit() -> None:
    assert extract_cnjs(f"processo {SECOND}") == [SECOND]


def test_normalize_cnj_accepts_both_formats() -> None:
    assert normalize_cnj(FIRST) == FIRST
    assert normalize_cnj(FIRST_DIGITS) == FIRST


@pytest.mark.parametrize("value", ["", "123", "abc", FIRST + "0"])
def test_normalize_cnj_rejects_invalid_values(value: str) -> None:
    with pytest.raises(ValueError, match="CNJ inválido"):
        normalize_cnj(value)


def test_collect_cnjs_deduplicates_across_sheets() -> None:
    sheets = {
        "Uma": pd.DataFrame({"texto": [f"{FIRST} e {FIRST_DIGITS}", SECOND, None]}),
        "Outra": pd.DataFrame({"processo": [FIRST, "sem cnj"]}),
    }

    assert collect_cnjs(sheets) == [FIRST, SECOND]
    assert count_cnjs(sheets) == 4


def test_collect_cnjs_reads_duplicate_column_names() -> None:
    frame = pd.DataFrame([[FIRST, SECOND]], columns=["processo", "processo"])

    assert collect_cnjs({"Uma": frame}) == [FIRST, SECOND]


def test_summarize_cnjs_matches_collect_and_count() -> None:
    sheets = {
        "Uma": pd.DataFrame({"texto": [f"{FIRST} e {FIRST_DIGITS}", SECOND, None]}),
        "Outra": pd.DataFrame({"processo": [FIRST, "sem cnj"]}),
    }

    found, unique = summarize_cnjs(sheets)

    assert found == count_cnjs(sheets) == 4
    assert unique == collect_cnjs(sheets) == [FIRST, SECOND]


def test_run_cnj_prepares_a_sorted_unique_list(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    with pd.ExcelWriter(source) as writer:
        pd.DataFrame({"texto": [f"{FIRST} e {FIRST_DIGITS}", SECOND]}).to_excel(
            writer, sheet_name="Uma", index=False
        )
        pd.DataFrame({"processo": [FIRST]}).to_excel(
            writer,
            sheet_name="Outra",
            index=False,
        )

    outcome = run_cnj(source)

    assert not (tmp_path / "output").exists()
    assert outcome.item.output_dir == tmp_path / "output"
    assert outcome.suggested_name == "entrada lista cnj.xlsx"
    assert outcome.cnjs == [FIRST, SECOND]
    assert outcome.found == 4
    assert outcome.duplicates == 2
    assert any("Duplicados removidos: 2" in line for line in outcome.log)

    saved = save_chosen([outcome.item], tmp_path / "lista.xlsx")
    assert saved is not None
    frame = read_workbook(saved[0], dtype=str)["PROCESSOS"]
    assert frame["PROCESSOS"].tolist() == [FIRST, SECOND]


def test_run_cnj_emits_stages_and_keeps_them_in_the_log(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    pd.DataFrame({"texto": [FIRST]}).to_excel(source, index=False)
    events = []

    outcome = run_cnj(source, progress=ProgressReporter(events.append))

    stages = [event.text for event in events if event.kind == "stage"]
    assert any("lendo e limpando planilha" in stage for stage in stages)
    assert any("procurando CNJs" in stage for stage in stages)
    assert any("CNJ(s) encontrado(s)" in stage for stage in stages)
    assert "procurando CNJs" in outcome.log.to_text()


def test_run_cnj_ignores_unselected_sheets(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    with pd.ExcelWriter(source) as writer:
        pd.DataFrame({"texto": [FIRST]}).to_excel(writer, sheet_name="Uma", index=False)
        pd.DataFrame({"processo": [SECOND]}).to_excel(
            writer, sheet_name="Outra", index=False
        )

    outcome = run_cnj(source, selected={"Uma"})

    assert outcome.cnjs == [FIRST]
    assert outcome.found == 1
    assert outcome.duplicates == 0


def test_run_cnj_without_matches_prepares_an_empty_list(tmp_path: Path) -> None:
    source = tmp_path / "vazia.xlsx"
    pd.DataFrame({"texto": ["nada aqui", None]}).to_excel(
        source,
        index=False,
    )

    outcome = run_cnj(source)

    assert outcome.cnjs == []
    assert outcome.found == 0
    assert outcome.duplicates == 0
    assert not (tmp_path / "output").exists()

    saved = save_to_output([outcome.item])
    assert saved[0].is_file()
    frame = read_workbook(saved[0], dtype=str)["PROCESSOS"]
    assert list(frame.columns) == ["PROCESSOS"]
    assert frame.empty


# --- PDF: quebra dentro do bloco, "quase CNJ" e páginas ---------------------


def test_wrapped_finds_block_broken_between_lines() -> None:
    text = "Processo 00012\n34-56.2024.8.26.0100 e outro"

    assert extract_cnjs(text) == []
    assert extract_cnjs_wrapped(text) == [FIRST]


def test_wrapped_keeps_cnj_followed_by_number_on_next_line() -> None:
    assert extract_cnjs_wrapped(f"{FIRST}\n5 itens") == [FIRST]


def test_wrapped_never_glues_two_number_lines_into_twenty_digits() -> None:
    assert extract_cnjs_wrapped("1234567890\n1234567890") == []


def test_near_cnj_lists_one_missing_digit_and_ignores_valid() -> None:
    text = f"{FIRST} · 0001234-56.2024.8.26.010 · 001234-56.2024.8.26.0100"

    assert extract_near_cnjs(text) == [
        "0001234-56.2024.8.26.010",
        "001234-56.2024.8.26.0100",
    ]


def test_near_cnj_broken_between_lines_is_found() -> None:
    assert extract_near_cnjs("x 00012\n34-56.2024.8.26.010 y") == [
        "0001234-56.2024.8.26.010"
    ]


def test_near_cnj_ignores_plain_nineteen_digits() -> None:
    assert extract_near_cnjs("1234567890123456789") == []


def test_pdf_collector_counts_pages_near_and_empty() -> None:
    collector = collect_pdf_pages(
        [
            (1, f"{FIRST}\n{SECOND}\n0001234-56.2024.8.26.010"),
            (2, "   \n"),
            (3, f"de novo {FIRST}"),
        ]
    )

    assert collector.cnjs == [(FIRST, [1, 3]), (SECOND, [1])]
    assert collector.found == 3
    assert collector.near == [("0001234-56.2024.8.26.010", 1)]
    assert collector.empty_pages == [2]
    assert collector.total_pages == 3
    assert collector.has_text


def test_pdf_collector_without_text() -> None:
    collector = collect_pdf_pages([(1, ""), (2, " ")])

    assert not collector.has_text
    assert collector.cnjs == []


# --- S41a: separador limitado (sem falso CNJ) ---------------------------------

_FALSE_CNJ = [
    "Conta 1234567 8920248260100",
    "123456789\n01234567890",
    "1234567          89\n\n\n2024 8 26 0100",
]


@pytest.mark.parametrize("text", _FALSE_CNJ)
def test_loose_numbers_are_not_a_cnj(text: str) -> None:
    assert extract_cnjs(text) == []
    assert extract_cnjs_wrapped(text) == []
    with pytest.raises(ValueError, match="CNJ inválido"):
        normalize_cnj(text.strip().removeprefix("Conta "))


def test_wrapped_punctuated_cnj_with_space_still_counts() -> None:
    text = "Processo 0001234-56.\n2024.8.26.0100 e 0009999 - 99.2024.8.26.0100"

    assert [normalize_cnj(v) for v in extract_cnjs_wrapped(text)] == [FIRST, SECOND]
