"""A documentação do contrato de plugins acompanha a versão da API (S47)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from xl_utils.core.plugins.api_version import API_MINOR, API_VERSION, api_label

DOCS = Path(__file__).resolve().parent.parent / "docs" / "plugins"
PAGES = ("api.md", "manifesto.md", "versionamento.md")


@pytest.mark.parametrize("page", PAGES)
def test_contract_pages_name_the_current_api(page: str) -> None:
    """A API atual aparece nas páginas que falam de ``api_version``."""
    text = (DOCS / page).read_text(encoding="utf-8")

    assert f'"{api_label(API_VERSION, API_MINOR)}"' in text


def test_the_refused_minor_matches_the_code() -> None:
    """“minor acima de N” na tabela de erros é o ``API_MINOR``."""
    text = (DOCS / "manifesto.md").read_text(encoding="utf-8")

    assert re.findall(r"minor acima de (\d+)", text) == [str(API_MINOR)]
