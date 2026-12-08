"""Fonte única dos nomes reservados do Windows (S41d, B3)."""

import pytest

from xl_utils.core.plugins.naming import WINDOWS_RESERVED, is_windows_reserved


@pytest.mark.parametrize("name", ["CON", "con.teste", "Lpt9.txt", "nul", "com1"])
def test_reserved_names_are_detected(name: str) -> None:
    assert is_windows_reserved(name)


@pytest.mark.parametrize("name", ["console", "com10", "autor.ferramenta", "lpt"])
def test_ordinary_names_pass(name: str) -> None:
    assert not is_windows_reserved(name)


def test_reserved_set_has_the_22_windows_names() -> None:
    assert len(WINDOWS_RESERVED) == 22
