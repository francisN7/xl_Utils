"""Painel de resultado e tema (S41c: E2-1, E2-3 a E2-6)."""

from __future__ import annotations

import asyncio
import dataclasses
import threading
from pathlib import Path

import flet as ft

from xl_utils.ui import theme
from xl_utils.ui.components import result_log as log_module
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.components.tool_layout import ToolLayout


def test_palettes_never_repeat_a_color() -> None:
    """E2-1: mapeamento por hex só é reversível se a paleta não repete cor."""
    for colors in theme.PALETTES.values():
        values = [value.upper() for value in dataclasses.asdict(colors).values()]
        assert len(values) == len(set(values))
    there = theme.color_mapping("dark", "light")
    back = theme.color_mapping("light", "dark")
    for token, value in dataclasses.asdict(theme.DARK).items():
        assert back[there[value.upper()].upper()] == value, token


def test_final_log_is_applied_on_the_loop(xlsx_file: Path, monkeypatch) -> None:
    """E2-3: o log final entra pelo loop, depois dos eventos ao vivo."""

    def handler(state, result, progress, _token) -> None:
        progress.note(state.log, "Etapa única")
        result.set_ready({}, "Pronto para salvar")

    layout = ToolLayout("Log", "Teste", run_handler=handler)
    layout.state.select_files([xlsx_file])
    threads: list[threading.Thread] = []
    original = layout.result.set_log

    def record(log) -> None:
        threads.append(threading.current_thread())
        original(log)

    monkeypatch.setattr(layout.result, "set_log", record)

    class Page:
        def run_task(self, callback, *args) -> None:
            asyncio.run(callback(*args))

    layout._page = lambda: Page()  # type: ignore[method-assign]
    layout.runner._run()

    assert threads
    assert all(thread is threading.main_thread() for thread in threads)
    assert layout.result.log._log.value.count("Etapa única") == 1


def test_long_log_shows_only_the_last_lines_and_copies_all() -> None:
    """E2-4: a tela mostra as últimas N linhas; copiar leva todas."""
    panel = ResultPanel()
    total = log_module.LOG_VISIBLE_LINES * 3

    for index in range(total):
        panel.append_log(f"linha {index}")

    shown = panel.log._log.value.splitlines()
    assert len(shown) <= log_module.LOG_VISIBLE_LINES + 1
    assert shown[-1] == f"linha {total - 1}"
    assert panel.log_text.splitlines() == [f"linha {i}" for i in range(total)]


class _Clipboard:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.value = ""

    async def set(self, value: str) -> None:
        if self.fail:
            raise RuntimeError("sem área de transferência")
        self.value = value


class _Page:
    def __init__(self) -> None:
        self.services: list[object] = []

    def run_task(self, callback, *args) -> None:
        asyncio.run(callback(*args))


def _panel_with(clipboard: _Clipboard) -> ResultPanel:
    panel = ResultPanel()
    panel.log._clipboard = clipboard  # type: ignore[assignment]
    panel._page = lambda: _Page()  # type: ignore[method-assign]
    panel.set_log(["[INFO] uma linha"])
    return panel


def test_copy_log_uses_the_flet_clipboard_and_says_so() -> None:
    """E2-5: copiar usa o clipboard do Flet e avisa o resultado."""
    clipboard = _Clipboard()
    panel = _panel_with(clipboard)

    panel.log.copy_log()

    assert clipboard.value == "[INFO] uma linha"
    assert panel.log._copy_note.visible
    assert "copiado" in panel.log._copy_note.value.lower()


def test_copy_failure_is_reported() -> None:
    """E2-5: falha ao copiar não some em silêncio."""
    panel = _panel_with(_Clipboard(fail=True))

    panel.log.copy_log()

    assert panel.log._copy_note.visible
    assert "não foi possível" in panel.log._copy_note.value.lower()


def test_log_header_actions_wrap_in_a_narrow_card() -> None:
    """S53: com o aviso à vista, o ícone de copiar não sai do cartão."""
    panel = ResultPanel()

    actions = panel.log.control.controls[0].controls[1]

    assert actions.wrap
    assert actions.expand
    assert actions.controls[-1] is panel.log._copy_button


def test_running_and_info_hide_the_previous_output(tmp_path: Path) -> None:
    """E2-6: executar de novo esconde o caminho e o “Abrir pasta” anteriores."""
    panel = ResultPanel()
    panel.set_success(tmp_path / "saida.xlsx", {}, "Salvo com sucesso")

    panel.set_running("Executando...")
    assert not panel.actions.path.visible
    assert not panel.actions._open_button.visible

    panel.set_success(tmp_path / "saida.xlsx", {}, "Salvo com sucesso")
    panel.set_info("Lendo as abas...")
    assert not panel.actions.path.visible
    assert not panel.actions._open_button.visible


def test_status_icon_follows_the_state() -> None:
    """S50: o ícone e a cor acompanham o estado do painel."""
    panel = ResultPanel()
    icon = panel.header._icon
    seen = [(icon.icon, icon.color)]

    panel.set_running("Executando...")
    seen.append((icon.icon, icon.color))
    panel.set_success(Path("saida.xlsx"), {}, "Salvo com sucesso")
    seen.append((icon.icon, icon.color))
    panel.set_error("Falhou")
    seen.append((icon.icon, icon.color))

    assert len({name for name, _ in seen}) == 4
    assert seen[2] == (ft.Icons.CHECK_CIRCLE, theme.palette.GREEN)


def test_log_box_takes_the_card_width() -> None:
    panel = ResultPanel()

    column = panel.log.control

    assert column.horizontal_alignment == ft.CrossAxisAlignment.STRETCH
