from datetime import date

import pandas as pd
import pytest

from xl_utils.core.tools.sort import (
    SortKey,
    SortKind,
    parse_date,
    parse_number,
    sort_frame,
    text_key,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1.234,56", 1234.56),
        ("1234,56", 1234.56),
        ("1234.56", 1234.56),
        ("1,234.56", 1234.56),
        ("1.234", 1234.0),
        ("12.345.678", 12345678.0),
        ("1.5", 1.5),
        ("R$ 1.000,00", 1000.0),
        ("R$ -10,00", -10.0),
        ("-R$ 10,00", -10.0),
        ("+R$ 1.000,00", 1000.0),
        ("-3,5", -3.5),
        (" 42 ", 42.0),
    ],
)
def test_parse_number_accepts_br_and_plain_formats(raw: str, expected: float) -> None:
    assert parse_number(raw) == expected


@pytest.mark.parametrize(
    "raw", ["abc", "1,2,3", "12a", "", "   ", "-R$ -10", None, float("nan")]
)
def test_parse_number_rejects_text_and_empty(raw: object) -> None:
    assert parse_number(raw) is None


@pytest.mark.parametrize(
    ("raw", "kind", "expected"),
    [
        ("31/12/2024", SortKind.DATE_BR, date(2024, 12, 31)),
        ("01/02/2024", SortKind.DATE_BR, date(2024, 2, 1)),
        ("01/02/2024", SortKind.DATE_US, date(2024, 1, 2)),
        ("12/31/24", SortKind.DATE_US, date(2024, 12, 31)),
        ("31-12-99", SortKind.DATE_BR, date(1999, 12, 31)),
        ("01.01.68", SortKind.DATE_BR, date(2068, 1, 1)),
        ("01/01/69", SortKind.DATE_US, date(1969, 1, 1)),
        ("2024-12-31", SortKind.DATE_BR, date(2024, 12, 31)),
        ("2024-12-31", SortKind.DATE_US, date(2024, 12, 31)),
    ],
)
def test_parse_date_by_kind(raw: str, kind: SortKind, expected: date) -> None:
    assert parse_date(raw, kind) == expected


@pytest.mark.parametrize(
    "raw",
    ["31/02/2024", "12/31/2024", "31/12/2024 14:30", "ontem", "2024-13-01", ""],
)
def test_parse_date_br_rejects_invalid(raw: str) -> None:
    assert parse_date(raw, SortKind.DATE_BR) is None


def test_text_key_ignores_case_and_accents() -> None:
    assert text_key("Édson") == text_key("edson") == text_key("EDSON")
    assert text_key("  ") is None


def test_sort_by_two_columns_with_different_kinds() -> None:
    frame = pd.DataFrame(
        {
            "Data": ["02/01/2024", "01/01/2024", "02/01/2024", "01/01/2024"],
            "Valor": ["10", "1.000,00", "2,5", "3"],
            "Id": ["a", "b", "c", "d"],
        }
    )
    keys = [
        SortKey("Data", SortKind.DATE_BR),
        SortKey("Valor", SortKind.NUMBER, descending=True),
    ]

    result = sort_frame(frame, keys)

    assert result.frame["Id"].tolist() == ["b", "d", "a", "c"]
    assert result.empty == result.unconverted == 0
    assert result.missing == []


def test_sort_keeps_original_values() -> None:
    frame = pd.DataFrame({"Valor": ["1.000,00", "R$ 5", "0010"]})

    result = sort_frame(frame, [SortKey("Valor", SortKind.NUMBER)])

    assert result.frame["Valor"].tolist() == ["R$ 5", "0010", "1.000,00"]


def test_sort_is_stable_on_ties_in_both_directions() -> None:
    frame = pd.DataFrame(
        {"Nome": ["Édson", "ana", "edson", "Ana", "EDSON"], "Id": list("12345")}
    )

    ascending = sort_frame(frame, [SortKey("Nome")])
    descending = sort_frame(frame, [SortKey("Nome", descending=True)])

    assert ascending.frame["Id"].tolist() == ["2", "4", "1", "3", "5"]
    assert descending.frame["Id"].tolist() == ["1", "3", "5", "2", "4"]


@pytest.mark.parametrize("descending", [False, True])
def test_empty_and_unconverted_go_last(descending: bool) -> None:
    frame = pd.DataFrame(
        {"Valor": ["abc", "3", None, "1", "", "x"], "Id": list("abcdef")}
    )

    result = sort_frame(frame, [SortKey("Valor", SortKind.NUMBER, descending)])

    head = ["b", "d"] if descending else ["d", "b"]
    assert result.frame["Id"].tolist() == [*head, "a", "c", "e", "f"]
    assert result.empty == 2
    assert result.unconverted == 2


def test_invalid_rows_still_follow_the_next_key() -> None:
    frame = pd.DataFrame({"Data": ["?", "?", "01/01/2024"], "Id": ["b", "a", "c"]})

    result = sort_frame(frame, [SortKey("Data", SortKind.DATE_BR), SortKey("Id")])

    assert result.frame["Id"].tolist() == ["c", "a", "b"]
    assert result.unconverted == 2


def test_missing_column_is_reported_and_ignored() -> None:
    frame = pd.DataFrame({"Id": ["b", "a"]})

    result = sort_frame(frame, [SortKey("Nada"), SortKey("Id")])

    assert result.frame["Id"].tolist() == ["a", "b"]
    assert result.missing == ["Nada"]


def test_empty_frame_and_no_keys_return_the_same_frame() -> None:
    empty = pd.DataFrame({"Id": []})
    frame = pd.DataFrame({"Id": ["b", "a"]})

    assert sort_frame(empty, [SortKey("Id")]).frame is empty
    assert sort_frame(frame, []).frame is frame


# --- S41a: data nativa do Excel pelo pipeline ---------------------------------


def test_parse_date_accepts_the_midnight_of_a_native_excel_date() -> None:
    assert parse_date("2024-03-01 00:00:00", SortKind.DATE_BR) == date(2024, 3, 1)
    assert parse_date("2024-03-01 00:00:00", SortKind.DATE_US) == date(2024, 3, 1)


@pytest.mark.parametrize(
    "raw", ["2024-03-01 10:30:00", "01/03/2024 00:00:00", "2024-03-01 00:00"]
)
def test_parse_date_still_refuses_typed_time(raw: str) -> None:
    assert parse_date(raw, SortKind.DATE_BR) is None


def test_native_excel_dates_sort_through_the_real_pipeline(tmp_path) -> None:
    from datetime import datetime

    from openpyxl import Workbook

    from xl_utils.core.tools.all_str import prepare_workbook

    source = tmp_path / "datas.xlsx"
    book = Workbook()
    sheet = book.active
    sheet.title = "Dados"
    sheet.append(["Quando"])
    for day in (datetime(2024, 3, 10), datetime(2023, 1, 5), datetime(2024, 1, 2)):
        sheet.append([day])
    book.save(source)

    frame = prepare_workbook(source)["Dados"]
    result = sort_frame(frame, [SortKey("Quando", SortKind.DATE_BR)])

    assert result.unconverted == 0
    assert [value[:10] for value in result.frame["Quando"]] == [
        "2023-01-05",
        "2024-01-02",
        "2024-03-10",
    ]
