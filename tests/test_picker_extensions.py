"""Extensões e texto do seletor vêm de ``core.mime`` (S41d, E2-12)."""

from xl_utils.core.mime import (
    OCR_ACCEPTED,
    PDF_ACCEPTED,
    SUPPORTED_SUFFIXES,
    picker_label,
    picker_suffixes,
)
from xl_utils.ui.components.file_input import FileInput


def test_picker_matches_what_the_reader_accepts() -> None:
    assert set(picker_suffixes()) == SUPPORTED_SUFFIXES
    assert set(picker_suffixes(PDF_ACCEPTED)) == PDF_ACCEPTED
    assert set(picker_suffixes(OCR_ACCEPTED)) == OCR_ACCEPTED
    for accepted in (SUPPORTED_SUFFIXES, PDF_ACCEPTED, OCR_ACCEPTED):
        extensions = FileInput(lambda _files: None, accepted=accepted)._extensions
        assert {f".{ext}" for ext in extensions} == accepted


def test_label_lists_every_accepted_suffix() -> None:
    label = picker_label()

    assert label == ".xlsx, .xlsm, .xls, .csv, .html, .htm"
    assert picker_label(PDF_ACCEPTED) == f"{label}, .pdf"
    assert picker_label(OCR_ACCEPTED) == ".pdf, .bmp, .jpeg, .jpg, .png, .tif, .tiff"
