"""Synthetic spreadsheets shared by the format and integration tests."""

from pathlib import Path

import pandas as pd
import pytest

FIXTURES = Path(__file__).parent / "fixtures"

_SHEET_NAME = "Dados"


@pytest.fixture(scope="session")
def sample_rows() -> dict[str, list[str]]:
    """Return the same fictional rows used by every test format."""
    return {
        "codigo": ["000123", "000045", "000007"],
        "cnj": [
            "0001234-56.2024.8.26.0100",
            "0009876-54.2023.8.26.0100",
            "0001111-11.2022.8.26.0100",
        ],
        "nome": ["João", "Conceição", "Ana"],
    }


@pytest.fixture
def xlsx_file(
    tmp_path: Path,
    sample_rows: dict[str, list[str]],
) -> Path:
    source = tmp_path / "entrada.xlsx"
    pd.DataFrame(sample_rows).to_excel(
        source,
        index=False,
        sheet_name=_SHEET_NAME,
    )
    return source


@pytest.fixture
def csv_file(
    tmp_path: Path,
    sample_rows: dict[str, list[str]],
) -> Path:
    source = tmp_path / "entrada.csv"
    pd.DataFrame(sample_rows).to_csv(source, index=False, encoding="utf-8")
    return source


@pytest.fixture
def html_file(
    tmp_path: Path,
    sample_rows: dict[str, list[str]],
) -> Path:
    source = tmp_path / "entrada.html"
    table = pd.DataFrame(sample_rows).to_html(index=False)
    source.write_text(
        '<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>'
        f"{table}</body></html>",
        encoding="utf-8",
    )
    return source


@pytest.fixture
def xls_file(tmp_path: Path) -> Path:
    source = tmp_path / "entrada.xls"
    source.write_bytes((FIXTURES / "minimo.xls").read_bytes())
    return source


class _MemoryVault:
    """Chaveiro em memória: nenhum teste toca o chaveiro real do usuário."""

    def __init__(self, *_args: object) -> None:
        self.tokens: dict[str, str] = {}

    def put(self, key: str, token: str) -> None:
        self.tokens[key] = token

    def get(self, key: str) -> str | None:
        return self.tokens.get(key)

    def delete(self, key: str) -> None:
        self.tokens.pop(key, None)


@pytest.fixture(autouse=True)
def _no_real_keyring(monkeypatch: pytest.MonkeyPatch) -> None:
    from xl_utils.shared import accounts

    monkeypatch.setattr(accounts, "KeyringVault", _MemoryVault)


@pytest.fixture(autouse=True)
def _isolated_app_data(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """Nenhum teste lê a pasta real do app (cliente OAuth, Picker, contas)."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path_factory.mktemp("appdata")))


@pytest.fixture(autouse=True)
def _palette_state(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cada teste começa (e termina) com a paleta escura ativa."""
    from xl_utils.ui import theme

    monkeypatch.setattr(theme, "palette", theme.DARK)


@pytest.fixture(autouse=True)
def _menu_band_state(monkeypatch: pytest.MonkeyPatch) -> None:
    """Reserva do menu do topo é estado de módulo: cada teste parte do largo."""
    from xl_utils.ui import theme

    monkeypatch.setattr(theme, "_menu_band_reserved", True)
    monkeypatch.setattr(theme, "_menu_bands", [])


@pytest.fixture(autouse=True)
def _responsive_state(monkeypatch: pytest.MonkeyPatch) -> None:
    """Largura da janela é estado de módulo: cada teste parte do largo."""
    from xl_utils.ui import responsive

    monkeypatch.setattr(responsive, "_width", None)
    monkeypatch.setattr(responsive, "_rules", [])
