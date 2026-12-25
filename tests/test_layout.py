import asyncio
import threading
from pathlib import Path

import flet as ft

from xl_utils.shared.progress import ProgressEvent
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.components.tool_layout import ToolLayout
from xl_utils.ui.state import ToolState


def _texts(control: object) -> list[str]:
    if isinstance(control, ft.Text):
        return [str(control.value)]

    found: list[str] = []
    content = getattr(control, "content", None)
    if content is not None:
        found.extend(_texts(content))
    for child in getattr(control, "controls", None) or []:
        found.extend(_texts(child))
    return found


def test_layout_without_options_hides_the_options_card() -> None:
    layout = ToolLayout(
        "Sem opções",
        "Teste",
        note="Comportamento fixo.",
    )

    texts = _texts(layout.control)

    assert "1. Entrada" in texts
    assert "2. Resultado" in texts
    assert "2. Opções" not in texts
    assert "3. Resultado" not in texts
    assert texts.count("Comportamento fixo.") == 1


def test_layout_with_options_keeps_the_options_card() -> None:
    layout = ToolLayout(
        "Com opções",
        "Teste",
        options=ft.Text("Campo editável"),
    )
    texts = _texts(layout.control)

    assert "2. Opções" in texts
    assert "3. Resultado" in texts


def test_run_handler_leaves_the_ui_thread(xlsx_file: Path, monkeypatch) -> None:
    handler_threads: list[threading.Thread] = []
    tokens = []

    def handler(
        state: ToolState,
        result: ResultPanel,
        progress,
        token,
    ) -> None:
        handler_threads.append(threading.current_thread())
        tokens.append(token)
        progress.file_started(state.files[0].name)
        progress.file_done(state.files[0].name)
        result.set_ready({}, "Concluído")

    layout = ToolLayout("Execução", "Teste", run_handler=handler)
    layout.state.select_files([xlsx_file])

    update_threads: list[threading.Thread] = []
    original_update = layout.result._update_now

    def record_update() -> None:
        update_threads.append(threading.current_thread())
        original_update()

    monkeypatch.setattr(layout.result, "_update_now", record_update)

    class FakePage:
        def run_task(self, callback) -> None:
            asyncio.run(callback())

    monkeypatch.setattr(layout, "_page", lambda: FakePage())
    layout.runner._run()

    assert handler_threads
    assert handler_threads[0] is not threading.main_thread()
    assert tokens == [layout.runner._token]
    assert all(thread is threading.main_thread() for thread in update_threads)
    assert layout.result.status == "Concluído"
    assert not layout.state.running
    assert not layout.busy.running
    assert "1 de 1 arquivo(s) concluído(s)" in " ".join(_texts(layout.result.control))


def test_labeled_inputs_require_all_entries(
    xlsx_file: Path,
    tmp_path: Path,
) -> None:
    agenda = tmp_path / "agenda.xlsx"
    processos = tmp_path / "processos.xlsx"
    agenda.write_bytes(xlsx_file.read_bytes())
    processos.write_bytes(xlsx_file.read_bytes())

    layout = ToolLayout("Entradas nomeadas", "Teste", inputs=("AGENDA", "PROCESSOS"))
    layout.inputs._file_inputs["AGENDA"].set_files([agenda])

    assert layout._run_button.disabled
    assert layout.state.inputs == {"AGENDA": agenda}

    layout.inputs._file_inputs["PROCESSOS"].set_files([processos])

    assert not layout._run_button.disabled
    assert layout.state.inputs == {"AGENDA": agenda, "PROCESSOS": processos}
    texts = _texts(layout.control)
    assert "AGENDA" in texts
    assert "PROCESSOS" in texts
    # S28a: entradas nomeadas também mostram os chips (ADR 0035).
    assert "Abas" in texts

    hidden = ToolLayout(
        "Primeira aba",
        "Teste",
        inputs=("AGENDA",),
        first_sheet_only=True,
    )
    hidden.inputs._file_inputs["AGENDA"].set_files([agenda])
    assert "Abas" not in _texts(hidden.control)


def test_custom_ready_and_hint_drive_the_button(
    xlsx_file: Path,
    tmp_path: Path,
) -> None:
    agenda = tmp_path / "agenda.xlsx"
    processos = tmp_path / "processos.xlsx"
    agenda.write_bytes(xlsx_file.read_bytes())
    processos.write_bytes(xlsx_file.read_bytes())

    def ready(_state: ToolState, files: dict[str, Path | None]) -> bool:
        return files.get("AGENDA") is not None and files.get("PROCESSOS") is not None

    def hint(_state: ToolState, files: dict[str, Path | None]) -> str | None:
        if files.get("AGENDA") is not None and files.get("PROCESSOS") is None:
            return "AGENDA: falta PROCESSOS"
        return None

    layout = ToolLayout(
        "Fluxo",
        "Teste",
        inputs=("AGENDA", "PROCESSOS"),
        ready=ready,
        hint=hint,
    )
    layout.inputs._file_inputs["AGENDA"].set_files([agenda])

    assert layout._run_button.disabled
    assert layout._summary.value == "AGENDA: falta PROCESSOS"

    layout.inputs._file_inputs["PROCESSOS"].set_files([processos])

    assert not layout._run_button.disabled
    assert layout._summary.value == "AGENDA: agenda.xlsx · PROCESSOS: processos.xlsx"


def test_execute_button_becomes_cancel_while_running(xlsx_file: Path) -> None:
    layout = ToolLayout(
        "Cancelamento",
        "Teste",
        run_handler=lambda *_args: None,
    )
    layout.state.select_files([xlsx_file])

    layout.runner._begin([])

    assert layout._cancel_button.visible
    assert not layout._run_button.visible
    assert not layout._cancel_button.disabled

    layout.runner._cancel_clicked()

    assert layout.runner._token is not None
    assert layout.runner._token.cancelled
    assert layout._cancel_button.disabled

    layout.runner._finish()

    assert layout._run_button.visible
    assert not layout._cancel_button.visible
    assert not layout._run_button.disabled


def test_progress_stage_updates_text_and_log_immediately() -> None:
    panel = ResultPanel()
    panel.set_running("Executando")
    panel.start_progress(1)

    panel.apply_progress(
        ProgressEvent(kind="stage", total=1, completed=0, line="Lendo planilha")
    )

    texts = _texts(panel.control)
    assert "Lendo planilha" in texts
    assert "[INFO] Lendo planilha" in texts
    assert panel.header._progress_bar.value is None


def test_progress_is_forwarded_to_whoever_covers_the_panel() -> None:
    panel = ResultPanel()
    seen: list[ProgressEvent] = []
    panel.on_progress = seen.append
    event = ProgressEvent(kind="stage", total=1, completed=0, line="Lendo")

    panel.apply_progress(event)

    assert seen == [event]


def test_progress_bar_is_indeterminate_while_a_file_runs() -> None:
    panel = ResultPanel()
    panel.set_running("Executando")
    panel.start_progress(2)

    panel.apply_progress(
        ProgressEvent(kind="file_started", total=2, completed=0, index=1, name="a")
    )
    assert panel.header._progress_bar.value is None

    panel.apply_progress(
        ProgressEvent(kind="file_done", total=2, completed=1, name="a")
    )
    assert panel.header._progress_bar.value == 0.5


def test_every_tool_page_can_be_built() -> None:
    from xl_utils.ui.pages import PAGES

    for tool in PAGES:
        control = tool.build(None)
        assert control is not None, tool.id


# S34: o painel só diz o que aconteceu.


def _save_item(tmp_path: Path):
    import pandas as pd

    from xl_utils.core.save import SaveItem

    return SaveItem(
        suggested_name="saida.xlsx",
        sheets={"Dados": pd.DataFrame({"nome": ["Ana"]})},
        output_dir=tmp_path / "output",
    )


class _TaskPage:
    def __init__(self) -> None:
        self.tasks: list[tuple[object, tuple[object, ...]]] = []

    def run_task(self, handler, *args) -> None:
        self.tasks.append((handler, args))


def test_idle_text_follows_the_attached_files(xlsx_file: Path) -> None:
    layout = ToolLayout("Idle", "Teste")

    layout.inputs._files_changed([xlsx_file])
    assert layout.result.kind == "idle"
    assert layout.result.status == "Pronto para executar."

    layout.inputs._files_changed([])
    assert layout.result.status == "Selecione um arquivo para começar."


def test_idle_text_waits_for_every_labeled_input(
    xlsx_file: Path,
    tmp_path: Path,
) -> None:
    agenda = tmp_path / "agenda.xlsx"
    processos = tmp_path / "processos.xlsx"
    agenda.write_bytes(xlsx_file.read_bytes())
    processos.write_bytes(xlsx_file.read_bytes())
    layout = ToolLayout("Rotuladas", "Teste", inputs=("AGENDA", "PROCESSOS"))

    layout.inputs._labeled_changed("AGENDA", [agenda])
    assert layout.result.status == "Selecione um arquivo para começar."

    layout.inputs._labeled_changed("PROCESSOS", [processos])
    assert layout.result.status == "Pronto para executar."


def test_save_to_output_does_not_mention_a_chosen_destination(
    tmp_path: Path,
) -> None:
    layout = ToolLayout("Salvar", "Teste")
    page = _TaskPage()
    layout._page = lambda: page  # type: ignore[method-assign]
    layout.state.save_items = [_save_item(tmp_path)]

    layout.saver._save_output_clicked()
    handler, args = page.tasks[0]
    asyncio.run(handler(*args))  # type: ignore[operator]

    detail = layout.result.detail
    assert layout.result.kind == "success"
    assert detail == "Arquivo gravado em output/."
    assert "destino escolhido" not in detail
    assert (tmp_path / "output" / "saida.xlsx").exists()


def test_save_dialog_names_the_chosen_destination(
    tmp_path: Path,
    monkeypatch,
) -> None:
    layout = ToolLayout("Salvar", "Teste")
    target = tmp_path / "escolhido.xlsx"

    async def save_file(**_kwargs) -> str:
        return str(target)

    monkeypatch.setattr(layout.saver._save_picker, "save_file", save_file)

    asyncio.run(layout.saver._pick_and_save([_save_item(tmp_path)]))

    assert layout.result.kind == "success"
    assert layout.result.detail == "Arquivo gravado no destino escolhido."
    assert target.exists()


def test_loading_notice_clears_when_the_sheets_arrive(xlsx_file: Path) -> None:
    layout = ToolLayout("Aviso", "Teste")
    layout.state.select_files([xlsx_file])
    layout.inputs.sheet_loading = True

    layout.runner._run()
    assert layout.result.kind == "info"
    assert layout.result.status == "Lendo as abas..."

    names, failures = layout.inputs._read_sheet_names([xlsx_file])
    layout.inputs._apply_sheet_names(names, failures)

    assert layout.result.kind == "idle"
    assert layout.result.status == "Pronto para executar."
    assert not layout._run_button.disabled


def test_loading_notice_clears_to_the_missing_input_text(
    xlsx_file: Path,
    tmp_path: Path,
) -> None:
    agenda = tmp_path / "agenda.xlsx"
    agenda.write_bytes(xlsx_file.read_bytes())
    layout = ToolLayout("Rotuladas", "Teste", inputs=("AGENDA", "PROCESSOS"))
    layout.inputs._input_files["AGENDA"] = agenda
    layout.state.select_files([agenda])
    layout.inputs.sheet_loading = True

    layout.runner._run()
    layout.inputs._apply_sheet_names(*layout.inputs._read_sheet_names([agenda]))

    assert layout.result.kind == "idle"
    assert layout.result.status == "Selecione um arquivo para começar."


def test_sheet_load_keeps_a_status_that_is_not_the_notice(xlsx_file: Path) -> None:
    layout = ToolLayout("Aviso", "Teste")
    layout.state.select_files([xlsx_file])
    layout.result.set_error("Falhou", "detalhe")

    layout.inputs._apply_sheet_names(*layout.inputs._read_sheet_names([xlsx_file]))

    assert layout.result.kind == "error"
    assert layout.result.status == "Falhou"


def _copies(xlsx_file: Path, tmp_path: Path, count: int) -> list[Path]:
    files = []
    for index in range(1, count + 1):
        path = tmp_path / f"arquivo{index}.xlsx"
        path.write_bytes(xlsx_file.read_bytes())
        files.append(path)
    return files


def test_sheet_load_shows_progress_per_file(
    xlsx_file: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    files = _copies(xlsx_file, tmp_path, 3)
    layout = ToolLayout("Progresso", "Teste")
    layout.state.select_files(files)
    layout.inputs.sheet_loading = True
    layout.sheet_selector.set_loading(True)
    layout.runner._run()
    seen: list[tuple[str, str]] = []

    async def to_thread(function, *args):
        seen.append((layout.sheet_selector._loading_text.value, layout.result.status))
        return function(*args)

    monkeypatch.setattr(asyncio, "to_thread", to_thread)
    asyncio.run(layout.inputs._load_sheet_names())

    assert seen == [(f"Lendo as abas ({index} de 3)...",) * 2 for index in range(1, 4)]
    assert not layout.inputs.sheet_loading
    assert layout.result.kind == "idle"
    assert layout.result.status == "Pronto para executar."
    assert layout.sheet_selector._loading_text.value == "Lendo as abas..."
    assert set(layout.state.sheet_names) == set(files)


def test_stale_sheet_load_leaves_the_new_notice_alone(
    xlsx_file: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    files = _copies(xlsx_file, tmp_path, 3)
    layout = ToolLayout("Obsoleta", "Teste")
    layout.state.select_files(files)
    layout.inputs.sheet_loading = True
    layout.runner._run()
    calls = 0

    async def to_thread(function, *args):
        nonlocal calls
        calls += 1
        if calls == 2:
            # Usuário troca os arquivos: começa uma leitura nova.
            layout.state.select_files(files[:1])
            layout.inputs.sheet_loading = True
            layout.sheet_selector.set_loading(True)
        return function(*args)

    monkeypatch.setattr(asyncio, "to_thread", to_thread)
    asyncio.run(layout.inputs._load_sheet_names())

    assert calls == 2
    assert layout.inputs.sheet_loading
    assert layout.sheet_selector._loading
    assert layout.result.kind == "info"
    assert layout.result.status.startswith("Lendo as abas")


def test_sheet_load_pushes_the_disabled_button_at_once(
    xlsx_file: Path,
    monkeypatch,
) -> None:
    layout = ToolLayout("Botão", "Teste")
    page = _TaskPage()
    monkeypatch.setattr(
        type(layout.control), "page", property(lambda _self: page), raising=False
    )
    pushed: list[bool] = []
    layout._refresh = lambda: pushed.append(layout._run_button.disabled)  # type: ignore[method-assign]
    layout.state.select_files([xlsx_file])

    layout.inputs._start_sheet_load()

    assert page.tasks
    assert pushed and pushed[-1] is True


def test_old_sheet_load_of_the_same_list_is_discarded(
    xlsx_file: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    files = _copies(xlsx_file, tmp_path, 2)
    layout = ToolLayout("Repetida", "Teste")
    layout.state.select_files(files)
    calls = 0

    async def to_thread(function, *args):
        nonlocal calls
        calls += 1
        if calls == 1:
            # Tira um arquivo e o devolve: a lista volta igual, a leitura não.
            layout.state.select_files(files[:1])
            layout.state.select_files(files)
        return function(*args)

    monkeypatch.setattr(asyncio, "to_thread", to_thread)
    asyncio.run(layout.inputs._load_sheet_names())

    assert calls == 1
    assert layout.state.sheet_names == {}
