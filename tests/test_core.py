import io
from pathlib import Path

import pandas as pd
import pytest

from xl_utils.core.io import read_workbook, save_workbook
from xl_utils.core.mime import resolve_suffix
from xl_utils.core.paths import unique_path
from xl_utils.core.text import remove_emojis


def test_remove_emojis_keeps_non_strings_and_line_breaks() -> None:
    assert remove_emojis(10) == 10
    assert remove_emojis("Ana 🙂\nSilva") == "Ana \nSilva"


def test_unique_path_increments(tmp_path: Path) -> None:
    first = unique_path(tmp_path, "saida")
    first.touch()

    assert unique_path(tmp_path, "saida").name == "saida_001.xlsx"


def test_resolve_suffix_uses_content_over_name(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    pd.DataFrame({"nome": ["Ana"]}).to_excel(source, index=False)
    renamed = tmp_path / "entrada.txt"
    source.rename(renamed)

    assert resolve_suffix(renamed) == ".xlsx"


def test_read_and_save_roundtrip(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    pd.DataFrame({"nome": ["Ana"], "valor": ["1"]}).to_excel(source, index=False)

    sheets = read_workbook(source, dtype=str)
    assert list(sheets) == ["Sheet1"]

    destination = save_workbook(sheets, tmp_path / "saida.xlsx")
    saved = read_workbook(destination, dtype=str)
    assert saved["Sheet1"].to_dict("list") == {
        "nome": ["Ana"],
        "valor": ["1"],
    }


def test_read_workbook_rejects_unknown_format(tmp_path: Path) -> None:
    unknown = tmp_path / "arquivo.bin"
    unknown.write_bytes(b"nao e planilha")

    with pytest.raises(ValueError, match="Formato não suportado"):
        read_workbook(unknown)


def test_save_workbook_forces_the_xlsx_suffix(tmp_path: Path) -> None:
    destination = save_workbook(
        {"Dados": pd.DataFrame({"nome": ["Ana"]})},
        tmp_path / "saida.csv",
    )

    assert destination == tmp_path / "saida.xlsx"
    assert destination.is_file()


def test_save_workbook_overwrite_writes_in_place(tmp_path: Path) -> None:
    target = tmp_path / "pasta" / "saida.xlsx"
    target.parent.mkdir()
    target.touch()

    destination = save_workbook(
        {"Dados": pd.DataFrame({"nome": ["Ana"]})}, target, overwrite=True
    )

    assert destination == target
    assert read_workbook(target, dtype=str)["Dados"]["nome"].tolist() == ["Ana"]
    assert sorted(target.parent.iterdir()) == [target]


# --- S41a: amostra do CSV e gravação literal ---------------------------------


def test_csv_utf8_with_accent_split_at_the_sample_edge(tmp_path: Path) -> None:
    from xl_utils.core.io import _CSV_SAMPLE_BYTES

    header = b"nome\n"
    # O "ã" (2 bytes) começa no último byte da amostra e termina fora dela.
    filler = b"a" * (_CSV_SAMPLE_BYTES - len(header) - 1)
    source = tmp_path / "longo.csv"
    source.write_bytes(header + filler + "ão\nsão\n".encode())

    frame = read_workbook(source, dtype=str)["Planilha1"]

    assert frame["nome"].tolist()[-1] == "são"
    assert frame["nome"].tolist()[0].endswith("ão")


_LONG_URL = "https://exemplo.com/?q=" + "x" * 2100
_LITERAL = ["=1+1", "=== titulo ===", _LONG_URL]


def _literal_cells(source: Path | io.BytesIO) -> list[tuple[object, str]]:
    from openpyxl import load_workbook

    sheet = load_workbook(source).active
    return [(cell.value, cell.data_type) for (cell,) in sheet.iter_rows(min_row=2)]


def test_save_workbook_keeps_formula_like_text_and_long_url(tmp_path: Path) -> None:
    target = save_workbook(
        {"Dados": pd.DataFrame({"texto": _LITERAL})}, tmp_path / "saida.xlsx"
    )

    assert _literal_cells(target) == [(value, "s") for value in _LITERAL]


def test_dump_workbook_keeps_formula_like_text_and_long_url() -> None:
    from xl_utils.core.io import dump_workbook

    data = dump_workbook({"Dados": pd.DataFrame({"texto": _LITERAL})})

    assert _literal_cells(io.BytesIO(data)) == [(value, "s") for value in _LITERAL]
