"""Resolução do ícone declarado pelo plugin."""

import flet as ft

from xl_utils.ui.icons import DEFAULT_PLUGIN_ICON, known_icon, plugin_icon


def test_known_name_resolves_to_material_icon() -> None:
    assert known_icon("table_chart")
    assert plugin_icon("table_chart") == ft.Icons.TABLE_CHART


def test_empty_or_unknown_falls_back_to_extension() -> None:
    assert not known_icon("")
    assert not known_icon("nao_existe")
    assert plugin_icon("") == DEFAULT_PLUGIN_ICON
    assert plugin_icon("nao_existe") == ft.Icons.EXTENSION
