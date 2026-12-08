"""Fonte única do lote, do prelúdio e das opções do Recortar (S41d)."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import pytest

from xl_utils.controllers.all_str import run_all_str
from xl_utils.controllers.cnj import run_cnj
from xl_utils.controllers.cut import MODE_PARTS, MODE_ROWS, run_cut, split_settings
from xl_utils.controllers.merge import run_merge
from xl_utils.core.errors import InputError
from xl_utils.shared.log import RunLog
from xl_utils.shared.progress import CancelToken, NullReporter
from xl_utils.ui.pages.batch import run_each

PRELUDE = (
    "Arquivo:",
    "lendo e limpando planilha",
    "planilha carregada",
    "Tipo detectado:",
)


def _workbook(path: Path) -> Path:
    frame = pd.DataFrame({"Processo": ["0000001-23.2024.8.26.0100", "x"]})
    frame.to_excel(path, index=False, sheet_name="Dados")
    return path


def _prelude_positions(log: RunLog, name: str) -> list[int]:
    """Posição de cada linha do prelúdio, a partir do ``Arquivo:`` de ``name``."""
    texts = [event.text for event in log.events]
    positions = [texts.index(f"Arquivo: {name}")]
    for marker in PRELUDE[1:]:
        start = positions[-1] + 1
        positions.append(
            next(i for i in range(start, len(texts)) if marker in texts[i])
        )
    return positions


def test_the_four_tools_log_the_prelude_in_the_same_order(tmp_path: Path) -> None:
    first = _workbook(tmp_path / "primeiro.xlsx")
    second = _workbook(tmp_path / "segundo.xlsx")

    logs = {
        "Tratar texto": run_all_str(first).log,
        "CNJ": run_cnj(first).log,
        "Recortar": run_cut(first, 1).log,
        "Mesclar": run_merge([(first, None), (second, None)]).log,
    }

    for tool, log in logs.items():
        positions = _prelude_positions(log, "primeiro.xlsx")
        assert positions == list(range(positions[0], positions[0] + 4)), tool
    second = _prelude_positions(logs["Mesclar"], "segundo.xlsx")
    assert second == list(range(second[0], second[0] + 4))


@dataclass
class _Fake:
    source: Path
    log: RunLog
    cancelled: bool = False


class _Progress(NullReporter):
    def __init__(self) -> None:
        self.started: list[str] = []
        self.done: list[str] = []

    def file_started(self, name: str) -> None:
        self.started.append(name)

    def file_done(self, name: str) -> None:
        self.done.append(name)


def _pending(*names: str) -> list[tuple[Path, None]]:
    return [(Path(name), None) for name in names]


def test_run_each_stops_between_files_when_cancelled() -> None:
    token = CancelToken()
    progress = _Progress()

    def call(source: Path, _selected: object) -> _Fake:
        token.cancel()
        return _Fake(source, RunLog())

    batch = run_each(_pending("a.xlsx", "b.xlsx"), token, progress, call)

    assert batch.cancelled
    assert [fake.source.name for fake in batch.outcomes] == ["a.xlsx"]
    assert batch.partial is None
    assert progress.started == ["a.xlsx"]
    assert progress.done == ["a.xlsx"]


def test_run_each_keeps_a_cancelled_file_as_partial_after_the_done_ones() -> None:
    progress = _Progress()

    def call(source: Path, _selected: object) -> _Fake:
        return _Fake(source, RunLog(), cancelled=source.name == "b.pdf")

    batch = run_each(_pending("a.pdf", "b.pdf", "c.pdf"), CancelToken(), progress, call)

    assert batch.cancelled
    assert [fake.source.name for fake in batch.outcomes] == ["a.pdf"]
    assert [fake.source.name for fake in batch.logged] == ["a.pdf", "b.pdf"]
    assert progress.started == ["a.pdf", "b.pdf"]
    assert progress.done == ["a.pdf"]


def test_split_settings_reads_the_number_of_the_chosen_mode() -> None:
    assert split_settings(MODE_ROWS, " 500 ", "x") == (MODE_ROWS, 500)
    assert split_settings(MODE_PARTS, "x", "3") == (MODE_PARTS, 3)
    assert split_settings("desconhecido", "10", "3") == (MODE_ROWS, 10)


@pytest.mark.parametrize(
    ("mode", "rows", "parts", "message"),
    [
        (MODE_ROWS, "abc", "2", "número inteiro de linhas por arquivo"),
        (MODE_ROWS, "0", "2", "linhas por arquivo deve ser maior que zero"),
        (MODE_PARTS, "10", "", "número inteiro de arquivos por aba"),
        (MODE_PARTS, "10", "-1", "arquivos por aba deve ser maior que zero"),
    ],
)
def test_split_settings_refuses_invalid_numbers(
    mode: str, rows: str, parts: str, message: str
) -> None:
    with pytest.raises(InputError, match=message):
        split_settings(mode, rows, parts)


def test_run_cut_refuses_zero_in_the_controller(tmp_path: Path) -> None:
    source = _workbook(tmp_path / "entrada.xlsx")

    with pytest.raises(InputError, match="maior que zero"):
        run_cut(source, parts=0)
