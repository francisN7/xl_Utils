"""Resolve o nome de ícone declarado por um plugin (``[ui] icon``, ADR 0036)."""

import flet as ft

DEFAULT_PLUGIN_ICON = ft.Icons.EXTENSION


def known_icon(name: str) -> bool:
    """Diz se o Flet tem um ícone Material com esse nome (``table_chart``)."""
    if not name:
        return False
    try:
        ft.Icons[name.upper()]
    except KeyError:
        return False
    return True


def plugin_icon(name: str) -> ft.IconData:
    """Ícone do plugin, ou ``EXTENSION`` se vazio ou desconhecido."""
    return ft.Icons[name.upper()] if known_icon(name) else DEFAULT_PLUGIN_ICON
