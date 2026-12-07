"""Cartões do Início e o rótulo curto de e-mail."""

from __future__ import annotations

import sys
from pathlib import Path

import flet as ft
from plugin_helpers import VALID_MANIFEST, installed_plugin

from xl_utils.shared.plugins.install import scan_installed
from xl_utils.shared.plugins.loader import MODULE_PREFIX
from xl_utils.ui.components.account_label import (
    EMAIL_LIMIT,
    email_text,
    short_email,
)
from xl_utils.ui.pages.home import HomePage, build_home
from xl_utils.ui.pages.registry import FOOTER_PAGES, TOOLS

LONG_EMAIL = "francisco.almeida@escritorio-advocacia.com.br"


def _cards(control: ft.Control) -> list[ft.Container]:
    """Acha os cartões clicáveis do hub, sem depender da ordem externa."""
    found: list[ft.Container] = []
    for child in getattr(control, "controls", None) or []:
        if isinstance(child, ft.Container) and child.on_click is not None:
            found.append(child)
        found.extend(_cards(child))
    content = getattr(control, "content", None)
    if content is not None:
        found.extend(_cards(content))
    return found


def test_home_has_four_native_tools_and_plugins_only_in_footer() -> None:
    assert [tool.id for tool in TOOLS] == ["all_str", "cnj", "cut", "merge"]
    assert [page.id for page in FOOTER_PAGES] == ["plugins"]
    assert len(_cards(build_home(lambda _tool_id: None))) == 4


def test_home_cards_keep_title_description_and_shortcut_inside_narrow_width() -> None:
    home = build_home(lambda _tool_id: None)
    cards = _cards(home)

    assert len(cards) == len(TOOLS)
    assert "plugins" not in {tool.id for tool in TOOLS}
    for card in cards:
        assert card.height == 200
        assert card.clip_behavior == ft.ClipBehavior.HARD_EDGE
        assert card.width is None  # a largura vem do ResponsiveRow

        column = card.content
        assert isinstance(column, ft.Column)
        title = column.controls[0].controls[1]
        description = column.controls[1]
        shortcut = column.controls[3]

        assert title.max_lines == 1
        assert title.no_wrap is True
        assert title.overflow == ft.TextOverflow.ELLIPSIS
        assert description.max_lines == 2
        assert description.overflow == ft.TextOverflow.ELLIPSIS
        assert description.tooltip == description.value
        assert shortcut.value == "Abrir ferramenta →"


def test_short_email_keeps_addresses_that_fit() -> None:
    assert short_email("ana@example.com") == "ana@example.com"


def test_short_email_truncates_with_ellipsis() -> None:
    short = short_email(LONG_EMAIL)

    assert short.endswith("…")
    assert len(short) == EMAIL_LIMIT
    assert LONG_EMAIL.startswith(short[:-1])


def test_email_text_exposes_the_full_value_in_a_delayed_tooltip() -> None:
    text = email_text(LONG_EMAIL)

    assert text.value == short_email(LONG_EMAIL)
    assert text.max_lines == 1
    assert text.overflow == ft.TextOverflow.ELLIPSIS
    assert isinstance(text.tooltip, ft.Tooltip)
    assert text.tooltip.message == LONG_EMAIL
    assert text.tooltip.wait_duration.seconds >= 2
    assert text.tooltip.wait_duration.seconds <= 3


def test_email_text_without_truncation_has_no_tooltip() -> None:
    text = email_text("ana@example.com")

    assert text.value == "ana@example.com"
    assert text.tooltip is None


def test_home_has_no_plugins_card() -> None:
    opened: list[str] = []
    home = build_home(opened.append)

    for card in _cards(home):
        card.on_click(None)

    assert opened == [tool.id for tool in TOOLS]
    assert "plugins" not in opened


MARKER = (
    "from pathlib import Path\n"
    "Path(__file__).parents[1].joinpath('data', 'imported.txt').write_text('x')\n"
    "def run(request):\n    return None\n"
)

ICON_LINE = 'default_all_sheets = true\nicon = "table_chart"'
ICON_MANIFEST = VALID_MANIFEST.replace(
    "api_version = 2", 'api_version = "2.2"'
).replace("default_all_sheets = true", ICON_LINE)


def _card_icon(card: ft.Container) -> ft.IconData:
    return card.content.controls[0].controls[0].content.icon


def _card_title(card: ft.Container) -> str:
    return card.content.controls[0].controls[1].value


def test_valid_plugins_become_cards_after_the_natives(tmp_path: Path) -> None:
    installed_plugin(tmp_path, plugin_id="autor.zeta", files={"main.py": MARKER})
    installed_plugin(tmp_path, plugin_id="autor.icone", manifest=ICON_MANIFEST)
    (tmp_path / "quebrado").mkdir()
    (tmp_path / "quebrado" / "plugin.toml").write_text("x = ", encoding="utf-8")
    scan = scan_installed(root=tmp_path)
    opened: list[str] = []
    home = HomePage(lambda _tool_id: None, on_open_plugin=opened.append)

    home.set_plugins(scan.valid)

    cards = _cards(home.control)
    assert len(cards) == len(TOOLS) + 2  # o inválido não ganha cartão
    plugin_cards = cards[len(TOOLS) :]
    assert {_card_icon(card) for card in plugin_cards} == {
        ft.Icons.TABLE_CHART,
        ft.Icons.EXTENSION,
    }
    for card in plugin_cards:
        assert card.height == 200
        card.on_click(None)
    assert sorted(opened) == ["autor.icone", "autor.zeta"]
    assert not (tmp_path / "autor.zeta" / "data" / "imported.txt").exists()
    assert not [name for name in sys.modules if name.startswith(MODULE_PREFIX)]

    home.set_plugins(())

    assert [_card_title(card) for card in _cards(home.control)] == [
        tool.label for tool in TOOLS
    ]
