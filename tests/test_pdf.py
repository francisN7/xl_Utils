from pathlib import Path

import pytest
from pdf_helpers import write_pdf

from xl_utils.core.mime import PDF_ACCEPTED, check_format, resolve_suffix
from xl_utils.core.pdf import PdfReadError, iter_pdf_pages, pdf_page_count


def test_iter_pdf_pages_returns_text_per_page_with_line_breaks(
    tmp_path: Path,
) -> None:
    source = write_pdf(tmp_path / "a.pdf", ["primeira\nsegunda", None, "ação"])

    pages = list(iter_pdf_pages(source))

    assert [page.number for page in pages] == [1, 2, 3]
    assert pages[0].text == "primeira\nsegunda"
    assert [page.has_text for page in pages] == [True, False, True]
    assert pages[2].text == "ação"
    assert pdf_page_count(source) == 3


def test_iter_pdf_pages_removes_emojis_like_all_str(tmp_path: Path) -> None:
    source = write_pdf(tmp_path / "a.pdf", ["texto"])
    page = next(iter_pdf_pages(source))

    assert page.text == "texto"


def test_broken_pdf_raises_readable_error(tmp_path: Path) -> None:
    source = tmp_path / "ruim.pdf"
    source.write_bytes(b"%PDF-1.4\nnada aqui")

    with pytest.raises(PdfReadError, match="ruim.pdf"):
        list(iter_pdf_pages(source))


def test_pdf_is_identified_only_where_accepted(tmp_path: Path) -> None:
    source = write_pdf(tmp_path / "a.pdf", ["x"])

    assert not check_format(source).identified
    check = check_format(source, PDF_ACCEPTED)
    assert check.identified
    assert check.effective == ".pdf"
    assert not check.diverges


def test_pdf_renamed_as_spreadsheet_is_read_as_pdf(tmp_path: Path) -> None:
    source = write_pdf(tmp_path / "a.xlsx", ["x"])

    assert resolve_suffix(source, PDF_ACCEPTED) == ".pdf"
    assert check_format(source, PDF_ACCEPTED).diverges
