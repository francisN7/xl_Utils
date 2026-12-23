"""Plugins: uma ação por vez na pasta de plugins (S41c, E1-2)."""

from __future__ import annotations

from pathlib import Path

import flet as ft
from plugin_helpers import valid_package, write_sidecar

from xl_utils.ui.pages.plugins import PluginsPage


class _Page:
    def __init__(self) -> None:
        self.dialog: ft.AlertDialog | None = None
        self.shown = 0
        self.tasks: list[tuple[object, tuple[object, ...]]] = []

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.dialog = dialog
        self.shown += 1

    def pop_dialog(self) -> None:
        self.dialog = None

    def run_task(self, handler: object, *args: object) -> None:
        self.tasks.append((handler, args))


def _confirm_button(dialog: ft.AlertDialog) -> ft.FilledButton:
    return next(
        action for action in dialog.actions if isinstance(action, ft.FilledButton)
    )


def _page(tmp_path: Path) -> tuple[PluginsPage, _Page, Path]:
    package = valid_package(tmp_path / "plugin.tar.xz")
    write_sidecar(package)
    plugins = PluginsPage(root=tmp_path / "plugins")
    fake = _Page()
    plugins._page = lambda: fake  # type: ignore[method-assign]
    return plugins, fake, package


def test_double_click_on_install_starts_one_task(tmp_path: Path) -> None:
    plugins, fake, package = _page(tmp_path)
    plugins._confirm(package, plugins.prepare(package))
    button = _confirm_button(fake.dialog)  # type: ignore[arg-type]

    button.on_click(None)
    button.on_click(None)

    assert len(fake.tasks) == 1


def test_remove_waits_for_the_running_install(tmp_path: Path) -> None:
    plugins, fake, package = _page(tmp_path)
    installed = plugins.install(package)
    plugins._confirm(package, plugins.prepare(package))
    _confirm_button(fake.dialog).on_click(None)  # type: ignore[arg-type]
    shown = fake.shown

    plugins._remove_clicked(installed.id, installed.name)

    assert fake.shown == shown
    assert len(fake.tasks) == 1


def test_double_click_on_remove_starts_one_task(tmp_path: Path) -> None:
    plugins, fake, package = _page(tmp_path)
    installed = plugins.install(package)
    plugins._remove_clicked(installed.id, installed.name)
    button = _confirm_button(fake.dialog)  # type: ignore[arg-type]

    button.on_click(None)
    button.on_click(None)

    assert len(fake.tasks) == 1


def test_busy_disables_install_and_the_list(tmp_path: Path) -> None:
    plugins, _, _ = _page(tmp_path)

    plugins._set_busy(True, "Instalando...")

    assert plugins._install_button.disabled
    assert plugins._list.disabled

    plugins._set_busy(False, "")

    assert not plugins._install_button.disabled
    assert not plugins._list.disabled
