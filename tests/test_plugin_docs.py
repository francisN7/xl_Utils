"""A documentação do contrato de plugins acompanha a versão da API (S47)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from xl_utils.core.plugins.api_version import (
    API_VERSION,
    MAX_MINOR,
    api_label,
)

DOCS = Path(__file__).resolve().parent.parent / "docs" / "plugins"
PAGES = ("api.md", "manifesto.md", "versionamento.md")


@pytest.mark.parametrize("page", PAGES)
def test_contract_pages_name_the_current_api(page: str) -> None:
    """A API atual e a mais nova da anterior aparecem nas páginas do contrato."""
    text = (DOCS / page).read_text(encoding="utf-8")

    assert f"api_version = {api_label(API_VERSION)}" in text
    assert f'"{api_label(2, MAX_MINOR[2])}"' in text


def test_the_refused_minor_matches_the_code() -> None:
    """“minor acima de N” na tabela de erros é a minor máxima de cada major."""
    text = (DOCS / "manifesto.md").read_text(encoding="utf-8")

    found = re.findall(r"minor acima de (\d+)", text)
    assert found == [str(MAX_MINOR[major]) for major in sorted(MAX_MINOR)]
