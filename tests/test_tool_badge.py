"""Etiqueta de situação do cabeçalho: regra pura e ligação com o layout (S64)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace

import flet as ft
import pandas as pd
import pytest

from xl_utils.ui import motion, theme
from xl_utils.ui.components import tool_layout
from xl_utils.ui.components.tool_badge import BadgeState, ToolBadge, badge_state
from xl_utils.ui.components.tool_layout import ToolLayout


def _state(**changes: object) -> BadgeState | None:
    values: dict[str, object] = {
        "blocked": False,
        "kind": "idle",
        "reason": "",
        "cancelling": False,
        "save_failed": False,
        "ready": False,
        "loading": False,
        "unknown_format": False,
        "previous": None,
    }
    values.update(changes)
    return badge_state(**values)  # pyright: ignore[reportArgumentType]


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, None),
        ({"ready": True}, BadgeState.READY),
        ({"ready": True, "unknown_format": True}, BadgeState.WARNING),
        ({"ready": True, "loading": True}, BadgeState.LOADING),
        ({"kind": "info", "loading": True}, BadgeState.LOADING),
        ({"kind": "info"}, BadgeState.WARNING),
        ({"kind": "running", "reason": "run"}, BadgeState.RUNNING),
        (
            {"kind": "running", "reason": "run", "cancelling": True},
            BadgeState.CANCELLING,
        ),
        ({"kind": "running", "reason": "save"}, BadgeState.SAVING),
        ({"kind": "running", "reason": "pick"}, BadgeState.SAVING),
        ({"kind": "running", "previous": BadgeState.UNSAVED}, BadgeState.UNSAVED),
        ({"kind": "ready", "reason": "save"}, BadgeState.UNSAVED),
        ({"kind": "ready", "save_failed": True}, BadgeState.SAVE_FAILED),
        ({"kind": "success"}, BadgeState.SAVED),
        ({"kind": "cancelled"}, BadgeState.CANCELLED),
        ({"kind": "error"}, BadgeState.FAILED),
        ({"kind": "success", "blocked": True}, BadgeState.BROKEN),
    ],
)
def test_badge_state(changes: dict[str, object], expected: BadgeState | None) -> None:
    assert _state(**changes) == expected


def test_badge_hides_without_state_and_spins_only_at_work() -> None:
    badge = ToolBadge()
    assert not badge.control.visible

    assert badge.show(BadgeState.RUNNING)
    assert not badge.show(BadgeState.RUNNING)
    assert badge.control.visible and badge.spinning and badge._ring.visible

    badge.keep_still()
    assert not badge._ring.visible
    assert badge._icon.visible and badge._icon.icon == ft.Icons.HOURGLASS_EMPTY

    badge.show(BadgeState.CANCELLED)
    assert badge.text == "Cancelado" and not badge.spinning
    assert badge._icon.color == theme.palette.YELLOW


def _attached(run_handler, path: Path) -> ToolLayout:
    layout = ToolLayout("Teste", "Descrição", run_handler=run_handler)
    assert layout.badge.text == ""
    layout.state.select_files([path])
    layout.inputs._inputs_changed()
    assert layout.badge.text == "Pronto"
    return layout


def test_badge_follows_run_save_and_new_input(xlsx_file: Path) -> None:
    seen: list[str] = []
    frames = {"Dados": pd.DataFrame({"a": [1]})}

    def run(_state, result, _progress, _token) -> None:
        seen.append(layout.badge.text)
        result.set_ready(frames, "Feito")

    layout = _attached(run, xlsx_file)
    layout.runner._run()

    assert seen == ["Executando"]
    assert layout.badge.text == "Falta salvar"
    layout.result.set_save_error("Não foi possível salvar")
    assert layout.badge.text == "Falha ao salvar"
    layout.result.set_success(xlsx_file, frames, "Salvo")
    assert layout.badge.text == "Salvo"
    layout.inputs._inputs_changed()
    assert layout.badge.text == "Pronto"


@pytest.mark.parametrize(
    ("outcome", "expected"),
    [("error", "Falhou"), ("cancel", "Cancelado"), ("info", "Atenção")],
)
def test_badge_follows_failure_cancel_and_notice(
    xlsx_file: Path, outcome: str, expected: str
) -> None:
    seen: list[str] = []

    def run(_state, result, _progress, _token) -> None:
        if outcome == "error":
            raise RuntimeError("falha de teste")
        if outcome == "cancel":
            layout.runner._cancel_clicked()
            seen.append(layout.badge.text)
            result.set_cancelled()
        else:
            result.set_info("Sem tabelas")

    layout = _attached(run, xlsx_file)
    layout.runner._run()

    assert layout.badge.text == expected
    assert seen == (["Cancelando"] if outcome == "cancel" else [])


def test_badge_shows_broken_tool(xlsx_file: Path) -> None:
    layout = _attached(None, xlsx_file)
    layout.blocked = True
    layout.refresh()

    assert layout.badge.text == "Com erro"


def test_badge_leaves_loading_when_files_are_cleared(xlsx_file: Path) -> None:
    layout = _attached(None, xlsx_file)
    layout.inputs.sheet_loading = True
    layout.refresh()
    assert layout.badge.text == "Lendo"

    layout.state.select_files([])
    layout.inputs._inputs_changed()

    assert layout.badge.text == ""


@pytest.mark.parametrize("less", [True, False])
def test_badge_stops_spinning_when_the_system_asks(
    monkeypatch: pytest.MonkeyPatch, less: bool
) -> None:
    async def answer() -> bool:
        return less

    monkeypatch.setattr(tool_layout, "wants_less_motion", answer)
    layout = ToolLayout("Teste", "Descrição")
    layout.badge.show(BadgeState.RUNNING)

    asyncio.run(layout._read_motion())

    assert layout.badge._ring.visible is not less


@pytest.mark.parametrize("answer", ["less", "normal", "missing"])
def test_wants_less_motion(monkeypatch: pytest.MonkeyPatch, answer: str) -> None:
    class Service:
        async def get_accessibility_features(self) -> SimpleNamespace:
            if answer == "missing":
                raise RuntimeError("sem serviço")
            return SimpleNamespace(
                disable_animations=False, reduce_motion=answer == "less"
            )

    monkeypatch.setattr(ft, "SemanticsService", Service)

    assert asyncio.run(motion.wants_less_motion()) is (answer == "less")


def test_badge_colors_follow_the_theme() -> None:
    badge = ToolBadge()
    badge.show(BadgeState.RUNNING)

    theme.restyle(badge.control, theme.color_mapping("dark", "light"))

    assert badge.text == "Executando"
    assert badge.control.bgcolor == theme.LIGHT.SURFACE
    assert badge.control.border is not None
    assert badge.control.border.top.color == theme.LIGHT.YELLOW
    assert badge._ring.color == theme.LIGHT.YELLOW
    assert badge._text.color == theme.LIGHT.YELLOW


def test_badge_warns_about_unknown_format(tmp_path: Path) -> None:
    path = tmp_path / "entrada.bin"
    path.write_bytes(b"\x00\x01\x02\x03" * 16)
    layout = ToolLayout("Teste", "Descrição")

    layout.state.select_files([path])
    layout.inputs._inputs_changed()

    assert layout.badge.text == "Atenção"
