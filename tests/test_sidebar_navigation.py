"""Navegação da sidebar por `id`, com Plugins fixo no rodapé."""

from pathlib import Path

import flet as ft

from xl_utils.shared import about
from xl_utils.shared.plugins.install import InstalledPlugin
from xl_utils.ui import theme
from xl_utils.ui.components.sidebar import (
    COMPACT_BREAKPOINT,
    COMPACT_WIDTH,
    HOME_ID,
    WIDE_WIDTH,
    Sidebar,
    is_compact_width,
)
from xl_utils.ui.pages.registry import FOOTER_PAGES, TOOLS


def _sidebar(selected: list[str]) -> Sidebar:
    return Sidebar(TOOLS, selected.append, footer=FOOTER_PAGES)


def _active(sidebar: Sidebar) -> list[str]:
    return [
        page_id
        for page_id, (container, _icon, _label) in sidebar._items.items()
        if container.bgcolor == theme.palette.SURFACE
    ]


def _labels(control: ft.Control) -> list[str]:
    found: list[str] = []
    if isinstance(control, ft.Text) and isinstance(control.value, str):
        found.append(control.value)
    for child in getattr(control, "controls", None) or []:
        found.extend(_labels(child))
    content = getattr(control, "content", None)
    if isinstance(content, ft.Control):
        found.extend(_labels(content))
    return found


def test_footer_order_is_plugins_theme_then_version() -> None:
    sidebar = _sidebar([])

    footer = sidebar.control.content.controls[-1]
    labels = _labels(footer)

    assert labels.index("Plugins") < labels.index(about.version_label())
    assert "uv · Python 3.15" not in labels
    status = footer.controls[-1].content.controls
    assert status == [
        sidebar._theme_button,
        sidebar._theme_icon_button,
        sidebar._version_button,
    ]
    navigation = sidebar.control.content.controls[1]
    assert "Plugins" not in _labels(navigation)


def test_footer_click_opens_plugins_and_marks_only_it() -> None:
    selected: list[str] = []
    sidebar = _sidebar(selected)
    assert _active(sidebar) == [HOME_ID]

    sidebar._click("plugins")

    assert selected == ["plugins"]
    assert _active(sidebar) == ["plugins"]

    sidebar._click("cut")

    assert selected == ["plugins", "cut"]
    assert _active(sidebar) == ["cut"]


def test_select_by_tool_id_ignores_list_position() -> None:
    sidebar = _sidebar([])

    for tool in (*TOOLS, *FOOTER_PAGES):
        sidebar.select(tool.id)
        assert _active(sidebar) == [tool.id]

    sidebar.select(HOME_ID)
    assert _active(sidebar) == [HOME_ID]


def test_compact_width_breakpoint() -> None:
    assert is_compact_width(375)
    assert is_compact_width(COMPACT_BREAKPOINT - 1)
    assert not is_compact_width(COMPACT_BREAKPOINT)
    assert not is_compact_width(1440)
    assert not is_compact_width(None)


def test_compact_rail_hides_labels_and_shows_tooltips() -> None:
    sidebar = _sidebar([])

    assert sidebar.set_compact(True)

    assert sidebar.compact
    assert sidebar.control.width == COMPACT_WIDTH
    for container, _icon, label in sidebar._items.values():
        assert label.visible is False
        assert container.tooltip == label.value
    assert sidebar._theme_button.visible is False
    assert sidebar._theme_icon_button.visible is True
    assert sidebar._version_text.visible is False
    assert sidebar._version_button.tooltip == "Sobre o xl_Utils"

    assert sidebar.set_compact(False)

    assert sidebar.control.width == WIDE_WIDTH
    for container, _icon, label in sidebar._items.values():
        assert label.visible is True
        assert container.tooltip is None
    assert sidebar._theme_button.visible is True
    assert sidebar._theme_icon_button.visible is False


def test_set_compact_only_changes_when_mode_changes() -> None:
    sidebar = _sidebar([])

    assert not sidebar.set_compact(False)
    assert sidebar.set_compact(True)
    assert not sidebar.set_compact(True)


def test_compact_preserves_selection_and_navigates() -> None:
    selected: list[str] = []
    sidebar = _sidebar(selected)
    sidebar._click("cut")

    sidebar.set_compact(True)
    assert _active(sidebar) == ["cut"]

    sidebar._click("plugins")
    assert selected == ["cut", "plugins"]
    assert _active(sidebar) == ["plugins"]

    sidebar.set_compact(False)
    assert _active(sidebar) == ["plugins"]


def test_compact_from_start_and_theme_toggle_in_rail() -> None:
    modes: list[str] = []
    sidebar = Sidebar(
        TOOLS,
        [].append,
        footer=FOOTER_PAGES,
        compact=True,
        on_theme_change=modes.append,
    )
    assert sidebar.control.width == COMPACT_WIDTH
    assert sidebar._theme_icon_button.tooltip == "Tema claro"

    sidebar._theme_icon_button.on_click(None)

    assert modes == ["light"]
    assert sidebar._theme_icon_button.tooltip == "Tema escuro"
    assert sidebar._theme_icon_button.icon == ft.Icons.DARK_MODE


def test_compact_rail_about_still_opens() -> None:
    opened: list[bool] = []
    sidebar = Sidebar(
        TOOLS, [].append, footer=FOOTER_PAGES, on_about=lambda: opened.append(True)
    )
    sidebar.set_compact(True)

    sidebar._version_button.on_click(None)

    assert opened == [True]


def _plugin(plugin_id: str, name: str) -> InstalledPlugin:
    return InstalledPlugin(plugin_id, name, "1.0.0", 2, Path("."), Path("."))


def _plugin_ids(sidebar: Sidebar) -> list[str]:
    return [key for key in sidebar._items if key.startswith("plugin:")]


def test_plugins_follow_the_tools_in_name_order_and_can_be_removed() -> None:
    sidebar = _sidebar([])
    fixed = len(sidebar._navigation.controls)

    sidebar.set_plugins([_plugin("b", "beta"), _plugin("a", "Alfa")])

    assert _plugin_ids(sidebar) == ["plugin:a", "plugin:b"]
    assert len(sidebar._navigation.controls) == fixed + 2
    assert _labels(sidebar._navigation)[fixed:] == ["Alfa", "beta"]

    sidebar.set_plugins([_plugin("b", "beta")])

    assert _plugin_ids(sidebar) == ["plugin:b"]
    assert len(sidebar._navigation.controls) == fixed + 1


def test_long_plugin_list_keeps_selection_and_rail_tooltips() -> None:
    sidebar = _sidebar([])
    plugins = [_plugin(f"p{n:02}", f"Plugin {n:02}") for n in range(15)]
    sidebar.set_plugins(plugins)
    sidebar.select("plugin:p03")
    sidebar.set_compact(True)
    sidebar.set_plugins(plugins)

    assert _active(sidebar) == ["plugin:p03"]
    assert sidebar._navigation.scroll == ft.ScrollMode.HIDDEN
    container, _icon, label = sidebar._items["plugin:p03"]
    assert container.tooltip == "Plugin 03"
    assert not label.visible and label.max_lines == 1


def test_waiting_dot_shows_in_both_widths_and_goes_away() -> None:
    sidebar = _sidebar([])
    sidebar.set_plugins([_plugin("a", "Alfa")])

    sidebar.set_waiting("plugin:a", True)
    sidebar.set_waiting("plugin:sumiu", True)

    assert sidebar._dots["plugin:a"].visible
    assert sidebar._items["plugin:a"][0].tooltip == "Alfa · Pergunta esperando"
    sidebar.set_compact(True)
    assert sidebar._dots["plugin:a"].visible

    sidebar.set_waiting("plugin:a", False)
    assert not sidebar._dots["plugin:a"].visible
    assert sidebar._items["plugin:a"][0].tooltip == "Alfa"
