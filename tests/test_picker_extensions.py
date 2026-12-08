"""Extensões e texto do seletor vêm de ``core.mime`` (S41d, E2-12)."""

from xl_utils.core.mime import (
    PDF_ACCEPTED,
    SUPPORTED_SUFFIXES,
    picker_label,
    picker_suffixes,
)
from xl_utils.ui.components.file_input import ALLOWED_EXTENSIONS, PDF_EXTENSIONS


def test_picker_matches_what_the_reader_accepts() -> None:
    assert set(picker_suffixes()) == SUPPORTED_SUFFIXES
    assert set(picker_suffixes(accepts_pdf=True)) == PDF_ACCEPTED
    assert {f".{ext}" for ext in ALLOWED_EXTENSIONS} == SUPPORTED_SUFFIXES
    assert {f".{ext}" for ext in PDF_EXTENSIONS} == PDF_ACCEPTED


def test_label_lists_every_accepted_suffix() -> None:
    label = picker_label()

    assert label == ".xlsx, .xlsm, .xls, .csv, .html, .htm"
    assert picker_label(accepts_pdf=True) == f"{label}, .pdf"
