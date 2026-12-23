"""Execução de plugin: request montado pelo host e saída validada."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from plugin_helpers import VALID_MANIFEST, installed_plugin

from xl_utils.controllers.all_str import run_all_str
from xl_utils.controllers.plugins import (
    PluginOutcome,
    execute_plugin,
    save_items_for,
)
from xl_utils.core.plugins.custom_screen import CustomAnswer
from xl_utils.core.plugins.errors import PluginError
from xl_utils.core.save import SaveItem
from xl_utils.shared.log import RunLog
from xl_utils.shared.plugins.loader import PluginLoader
from xl_utils.shared.progress import CancelToken, NullReporter

DETAILS = """\
import pandas as pd

from xl_utils.shared.plugins.api import PluginResult


def run(request):
    names = [name for names in request.sheets.values() for name in names]
    frame = pd.DataFrame(
        {
            "aba": names,
            "arquivo": [path.name for path in request.files] * len(names),
        }
    )
    message = (
        f"{request.options['modo']}|{request.app_version}|"
        f"{request.data_dir == request.plugin_dir / 'data'}"
    )
    return PluginResult(frames={"dados": frame}, message=message)
"""


def execute(plugin, tmp_path: Path, *, options=None):
    return execute_plugin(
        plugin,
        loader=PluginLoader(),
        files=(tmp_path / "entrada.xlsx",),
        inputs={},
        sheets={tmp_path / "entrada.xlsx": ("A", "B")},
        options={"modo": "b"} if options is None else options,
        log=RunLog(),
        progress=NullReporter(),
        token=CancelToken(),
        app_version="0.3.0",
    )


def test_execute_builds_the_request_and_reads_the_result(tmp_path: Path) -> None:
    plugin = installed_plugin(tmp_path, files={"main.py": DETAILS})

    outcome = execute(plugin, tmp_path)

    frame = outcome.frames["dados"]
    assert list(frame["arquivo"]) == ["entrada.xlsx", "entrada.xlsx"]
    assert list(frame["aba"]) == ["A", "B"]
    assert outcome.message == "b|0.3.0|True"
    assert outcome.save_items == ()


def test_execute_reuses_the_imported_module(tmp_path: Path) -> None:
    source = (
        "from xl_utils.shared.plugins.api import PluginResult\n\n"
        "import_count = 1\n\n\n"
        "def run(request):\n"
        "    return PluginResult(message=str(import_count))\n"
    )
    plugin = installed_plugin(tmp_path, files={"main.py": source})
    loader = PluginLoader()

    first = execute_plugin(
        plugin,
        loader=loader,
        files=(),
        inputs={},
        sheets={},
        options={},
        log=RunLog(),
        progress=NullReporter(),
        token=CancelToken(),
        app_version="0.3.0",
    )
    second = execute_plugin(
        plugin,
        loader=loader,
        files=(),
        inputs={},
        sheets={},
        options={},
        log=RunLog(),
        progress=NullReporter(),
        token=CancelToken(),
        app_version="0.3.0",
    )

    assert first.message == "1"
    assert second.message == "1"
    assert loader.loaded_ids() == (plugin.id,)


@pytest.mark.parametrize(
    "source",
    [
        "def run(request):\n    return {'x': 1}\n",
        "def run(request):\n    return None\n",
    ],
)
def test_result_must_be_a_plugin_result(tmp_path: Path, source: str) -> None:
    plugin = installed_plugin(tmp_path, files={"main.py": source})

    with pytest.raises(PluginError) as info:
        execute(plugin, tmp_path)

    assert info.value.code == "result_invalid"


def test_frames_must_map_names_to_dataframes(tmp_path: Path) -> None:
    plugin = installed_plugin(
        tmp_path,
        files={
            "main.py": (
                "from xl_utils.shared.plugins.api import PluginResult\n\n\n"
                "def run(request):\n"
                "    return PluginResult(frames={'a': [1, 2]})\n"
            )
        },
    )

    with pytest.raises(PluginError) as info:
        execute(plugin, tmp_path)

    assert info.value.code == "result_invalid"


def test_message_must_be_text(tmp_path: Path) -> None:
    plugin = installed_plugin(
        tmp_path,
        files={
            "main.py": (
                "from xl_utils.shared.plugins.api import PluginResult\n\n\n"
                "def run(request):\n"
                "    frame = __import__('pandas').DataFrame()\n"
                "    return PluginResult(frames={'a': frame}, message=3)\n"
            )
        },
    )

    with pytest.raises(PluginError) as info:
        execute(plugin, tmp_path)

    assert info.value.code == "result_invalid"


def test_plugin_exception_keeps_the_original_type(tmp_path: Path) -> None:
    plugin = installed_plugin(
        tmp_path,
        files={"main.py": "def run(request):\n    raise RuntimeError('boom')\n"},
    )

    with pytest.raises(RuntimeError, match="boom"):
        execute(plugin, tmp_path)


def test_save_items_are_validated(tmp_path: Path) -> None:
    plugin = installed_plugin(
        tmp_path,
        files={
            "main.py": (
                "from xl_utils.shared.plugins.api import PluginResult\n\n\n"
                "def run(request):\n"
                "    return PluginResult(save_items=('nao-e-item',))\n"
            )
        },
    )

    with pytest.raises(PluginError) as info:
        execute(plugin, tmp_path)

    assert info.value.code == "result_invalid"


def test_default_options_are_not_invented(tmp_path: Path) -> None:
    """O controller repassa o mapping já validado pela página."""
    plugin = installed_plugin(
        tmp_path,
        files={
            "main.py": (
                "from xl_utils.shared.plugins.api import PluginResult\n\n\n"
                "def run(request):\n"
                "    return PluginResult(message=','.join(sorted(request.options)))\n"
            )
        },
    )

    outcome = execute(plugin, tmp_path, options={})

    assert outcome.message == ""


ECHO = """\
from xl_utils.shared.plugins.api import PluginResult


def run(request):
    frames = {}
    for path in request.files:
        frames.update(request.reader.read(path))
    return PluginResult(frames=frames, message="ok")
"""


@pytest.mark.parametrize("fixture", ["xlsx_file", "xls_file", "csv_file", "html_file"])
def test_reader_gives_the_plugin_the_same_text_as_the_natives(
    tmp_path: Path,
    fixture: str,
    request: pytest.FixtureRequest,
) -> None:
    source: Path = request.getfixturevalue(fixture)
    native = run_all_str(source).sheets
    plugin = installed_plugin(tmp_path / "plugins", files={"main.py": ECHO})
    log = RunLog()

    outcome = execute_plugin(
        plugin,
        loader=PluginLoader(),
        files=(source,),
        inputs={},
        sheets={source: tuple(native)},
        options={"modo": "a"},
        log=log,
        progress=NullReporter(),
        token=CancelToken(),
        app_version="0.3.0",
    )

    assert list(outcome.frames) == list(native)
    for name, frame in native.items():
        pd.testing.assert_frame_equal(outcome.frames[name], frame)
    assert f"{source.name}: {len(native)} aba(s)" in log.to_text()


def _frames_outcome(*items: SaveItem) -> PluginOutcome:
    frame = pd.DataFrame({"A": ["1"]})
    return PluginOutcome(frames={"Saída": frame}, message="", save_items=items)


def test_save_items_for_builds_one_workbook_next_to_the_first_file(
    tmp_path: Path,
) -> None:
    plugin = installed_plugin(tmp_path / "plugins")
    source = tmp_path / "dados" / "entrada.xlsx"

    items = save_items_for(
        plugin, "Meu: Teste", _frames_outcome(), files=[source], inputs={}
    )

    assert len(items) == 1
    assert items[0].suggested_name.endswith(f"_{plugin.version}.xlsx")
    assert ":" not in items[0].suggested_name
    assert items[0].output_dir == tmp_path / "dados" / "output"
    assert list(items[0].sheets) == ["Saída"]


def test_save_items_for_uses_named_inputs_then_the_current_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plugin = installed_plugin(tmp_path / "plugins")
    named = tmp_path / "base" / "clientes.xlsx"
    monkeypatch.chdir(tmp_path)

    by_input = save_items_for(
        plugin, "T", _frames_outcome(), files=[], inputs={"base": named}
    )
    without = save_items_for(plugin, "T", _frames_outcome(), files=[], inputs={})

    assert by_input[0].output_dir == tmp_path / "base" / "output"
    assert without[0].output_dir == tmp_path / "output"


def test_save_items_for_keeps_the_plugin_items_and_skips_empty_runs(
    tmp_path: Path,
) -> None:
    plugin = installed_plugin(tmp_path / "plugins")
    own = SaveItem(suggested_name="proprio.xlsx", sheets={}, output_dir=tmp_path)
    empty = PluginOutcome(frames={}, message="", save_items=())

    assert save_items_for(plugin, "T", _frames_outcome(own), files=[], inputs={}) == [
        own
    ]
    assert save_items_for(plugin, "T", empty, files=[], inputs={}) == []


ASKING = """\
from xl_utils.shared.plugins.api import CustomScreen, CustomView, PluginResult


def run(request):
    screen = CustomScreen("t", lambda _c: CustomView(None, lambda: None))
    return PluginResult(message=request.ui.ask(screen).value)
"""


def asking_plugin(tmp_path: Path, api: str = '"2.3"'):
    return installed_plugin(
        tmp_path,
        manifest=VALID_MANIFEST.replace("api_version = 2", f"api_version = {api}"),
        files={"main.py": ASKING},
    )


def execute_asking(plugin, tmp_path: Path, present=None, token=None):
    return execute_plugin(
        plugin,
        loader=PluginLoader(),
        files=(tmp_path / "entrada.xlsx",),
        inputs={},
        sheets={},
        options={},
        log=RunLog(),
        progress=NullReporter(),
        token=token or CancelToken(),
        app_version="0.5.0",
        present=present,
    )


def test_run_receives_the_answer_from_the_host(tmp_path: Path) -> None:
    outcome = execute_asking(
        asking_plugin(tmp_path),
        tmp_path,
        present=lambda _, pending: pending.answer(CustomAnswer("ok")),
    )
    assert outcome.message == "ok"


def test_closing_the_screen_ends_the_run_as_cancelled(tmp_path: Path) -> None:
    token = CancelToken()
    outcome = execute_asking(
        asking_plugin(tmp_path),
        tmp_path,
        present=lambda _, pending: pending.close(),
        token=token,
    )
    assert outcome == PluginOutcome(frames={}, message="", save_items=())
    assert token.cancelled


@pytest.mark.parametrize(
    ("api", "hint"), [('"2.2"', '"2.3"'), ('"2.3"', "tela"), ("3", "tela")]
)
def test_ask_without_screen_fails_at_once(tmp_path: Path, api, hint) -> None:
    with pytest.raises(PluginError) as error:
        execute_asking(asking_plugin(tmp_path, api), tmp_path)
    assert error.value.code == "ui_unavailable"
    assert hint in str(error.value)
