from pathlib import Path

from xl_utils.core.tools.merge import ColumnRef
from xl_utils.ui import theme
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.pages.merge import MergeOptions
from xl_utils.ui.state import ToolState


def _refs() -> list[ColumnRef]:
    return [
        ColumnRef(Path("a.xlsx"), "Uma", "NOME"),
        ColumnRef(Path("b.xlsx"), "Uma", "NOME"),
        ColumnRef(Path("b.xlsx"), "Uma", "ID"),
    ]


def _panel(
    monkeypatch,
    refs: list[ColumnRef],
) -> tuple[ToolState, OverlayHost, MergeOptions]:
    state = ToolState()
    state.files = [Path("a.xlsx"), Path("b.xlsx")]
    state.sheet_names = {path: ["Uma"] for path in state.files}
    state.selected_sheets = {path: {"Uma"} for path in state.files}
    monkeypatch.setattr(
        "xl_utils.ui.pages.merge.inspect_columns",
        lambda _sources: list(refs),
    )
    overlay = OverlayHost()
    return state, overlay, MergeOptions(state, overlay)


def test_maximize_stays_hidden_without_columns(monkeypatch) -> None:
    state, overlay, panel = _panel(monkeypatch, [])

    assert state.files
    assert not panel._maximize_button.visible
    assert not overlay.control.visible


def test_maximize_covers_the_page_and_confirm_restores(monkeypatch) -> None:
    _state, overlay, panel = _panel(monkeypatch, _refs())
    before = [list(group) for group in panel._groups]

    assert panel._maximize_button.visible
    assert not panel._confirm.visible
    assert not overlay.control.visible

    panel._maximize()

    assert overlay.control.visible
    assert overlay._slot.content is panel._panel
    assert panel._confirm.visible
    assert len(panel._full_board.controls) == len(panel._board.controls)

    panel._confirm.on_click(None)

    assert not overlay.control.visible
    assert not panel._confirm.visible
    assert panel._groups == before


def test_restore_button_and_theme_change_keep_the_groups(monkeypatch) -> None:
    _state, overlay, panel = _panel(monkeypatch, _refs())
    panel._maximize()

    mapping = theme.color_mapping("dark", "light")
    theme.apply("light")
    try:
        theme.restyle(overlay.control, mapping)

        assert overlay.control.visible
        assert overlay.control.bgcolor == theme.LIGHT["BACKGROUND"]
        assert panel._confirm.visible
    finally:
        theme.apply("dark")

    panel._restore_button.on_click(None)

    assert not overlay.control.visible
    assert not panel._confirm.visible


def test_moving_a_chip_in_fullscreen_survives_the_return(monkeypatch) -> None:
    _state, overlay, panel = _panel(monkeypatch, _refs())
    nome_a, nome_b = panel._groups[0]

    panel._maximize()
    panel._move(nome_b, 0, 0)

    assert panel._groups[0] == [nome_b, nome_a]
    assert overlay.control.visible

    panel._restore()

    assert not overlay.control.visible
    assert panel._groups[0] == [nome_b, nome_a]


def test_refresh_without_columns_leaves_fullscreen(monkeypatch) -> None:
    _state, overlay, panel = _panel(monkeypatch, _refs())
    panel._maximize()
    assert overlay.control.visible

    monkeypatch.setattr(
        "xl_utils.ui.pages.merge.inspect_columns",
        lambda _sources: [],
    )
    panel._columns_cache.clear()
    panel.refresh()

    assert not overlay.control.visible
    assert not panel._confirm.visible
    assert not panel._maximize_button.visible


def test_fullscreen_move_updates_the_overlay_panel(monkeypatch) -> None:
    """E1-9: na tela cheia, mover um chip atualiza o painel do OverlayHost."""
    _state, overlay, panel = _panel(monkeypatch, _refs())
    panel._maximize()
    updated: list[str] = []
    monkeypatch.setattr(panel.control, "update", lambda: updated.append("cartão"))
    monkeypatch.setattr(overlay, "_refresh", lambda: updated.append("tela cheia"))

    nome_a, nome_b = panel._groups[0]
    panel._move(nome_b, 0, 0)

    assert "tela cheia" in updated


def test_marking_another_sheet_keeps_the_manual_alignment(monkeypatch) -> None:
    """E1-8: mudar as colunas não desfaz o alinhamento manual."""
    a_nome, b_nome, b_id = _refs()
    state, _overlay, panel = _panel(monkeypatch, [a_nome, b_nome, b_id])
    panel._add_group(len(panel._groups))
    panel._move(b_nome, len(panel._groups) - 1, 0)  # NOME de b sai para o fim
    panel._move(b_id, 0, 1)  # ID de b junto com NOME de a
    assert panel._groups[0] == [a_nome, b_id]

    extra = ColumnRef(Path("a.xlsx"), "Duas", "NOME")
    monkeypatch.setattr(
        "xl_utils.ui.pages.merge.inspect_columns",
        lambda _sources: [a_nome, b_nome, b_id, extra],
    )
    state.sheet_names[Path("a.xlsx")] = ["Uma", "Duas"]
    state.selected_sheets[Path("a.xlsx")] = {"Uma", "Duas"}
    panel.refresh()

    assert panel._groups[0] == [a_nome, b_id, extra]
    assert [b_nome] in panel._groups


def test_columns_are_read_once_per_selection(monkeypatch) -> None:
    """E1-7: refresh repetido com a mesma seleção não relê os arquivos."""
    calls: list[object] = []
    state, _overlay, panel = _panel(monkeypatch, _refs())
    monkeypatch.setattr(
        "xl_utils.ui.pages.merge.inspect_columns",
        lambda sources: calls.append(sources) or list(_refs()),
    )

    panel.refresh()
    panel.refresh()
    assert len(calls) == 0  # a seleção do primeiro refresh já está no cache

    state.selected_sheets[Path("a.xlsx")] = {"Uma"}
    state.sheet_names[Path("a.xlsx")] = ["Uma", "Duas"]
    state.selected_sheets[Path("b.xlsx")] = set()
    panel.refresh()
    state.selected_sheets[Path("b.xlsx")] = {"Uma"}
    panel.refresh()
    assert len(calls) == 0


def test_columns_are_read_off_the_ui_thread(monkeypatch) -> None:
    """E1-7: com página, a leitura vai para a thread e o quadro fica até chegar."""
    import asyncio
    import threading

    threads: list[threading.Thread] = []
    state, _overlay, panel = _panel(monkeypatch, _refs())
    before = [list(group) for group in panel._groups]

    def read(_sources):
        threads.append(threading.current_thread())
        return list(_refs())

    monkeypatch.setattr("xl_utils.ui.pages.merge.inspect_columns", read)
    tasks: list[tuple[object, tuple[object, ...]]] = []

    class Page:
        def run_task(self, handler, *args) -> None:
            tasks.append((handler, args))

    panel._page = lambda: Page()  # type: ignore[method-assign]
    state.sheet_names[Path("a.xlsx")] = ["Uma", "Duas"]
    state.selected_sheets[Path("a.xlsx")] = {"Uma", "Duas"}
    panel.refresh()

    assert threads == []
    assert panel._groups == before
    assert panel._hint.value == "Lendo as colunas..."

    handler, args = tasks[0]
    asyncio.run(handler(*args))  # type: ignore[operator]

    assert threads and threads[0] is not threading.main_thread()
    assert panel._hint.value != "Lendo as colunas..."
