"""Cartões do Início e o rótulo curto de e-mail."""

from __future__ import annotations

import sys
from pathlib import Path

import flet as ft
from plugin_helpers import VALID_MANIFEST, installed_plugin

from xl_utils.shared.plugins.install import scan_installed
from xl_utils.shared.plugins.loader import MODULE_PREFIX
from xl_utils.ui import theme
from xl_utils.ui.components.account_label import (
    EMAIL_LIMIT,
    email_text,
    short_email,
)
from xl_utils.ui.pages.home import (
    CARD_HEIGHT,
    DESCRIPTION_MAX_LINES,
    HOME_TITLE,
    TITLE_MAX_LINES,
    HomePage,
    build_home,
)
from xl_utils.ui.pages.registry import FOOTER_PAGES, TOOLS

LONG_EMAIL = "francisco.almeida@escritorio-advocacia.example"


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


def test_home_has_five_native_tools_and_plugins_only_in_footer() -> None:
    assert [tool.id for tool in TOOLS] == ["pdf_xlsx", "cnj", "merge", "cut", "all_str"]
    assert [tool.label for tool in TOOLS] == sorted(tool.label for tool in TOOLS)
    assert [page.id for page in FOOTER_PAGES] == ["plugins"]
    assert len(_cards(build_home(lambda _tool_id: None))) == 5


def _card_parts(card: ft.Container) -> tuple[ft.Text, ft.Container, ft.Text]:
    """Título, caixa da descrição e atalho de um cartão."""
    column = card.content
    assert isinstance(column, ft.Column)
    return column.controls[0].controls[1], column.controls[1], column.controls[2]


def _assert_card_without_title_cut(card: ft.Container) -> None:
    assert card.height == CARD_HEIGHT
    assert card.clip_behavior == ft.ClipBehavior.HARD_EDGE
    assert card.width is None  # a largura vem do ResponsiveRow

    title, box, shortcut = _card_parts(card)
    description = box.content

    # Título quebra linha; "…" só para nome que não cabe em duas linhas.
    assert title.max_lines == TITLE_MAX_LINES == 2
    assert not title.no_wrap
    assert title.tooltip == title.value
    # Descrição ocupa a sobra do cartão e só corta no fim.
    assert box.expand is True
    assert box.clip_behavior == ft.ClipBehavior.HARD_EDGE
    assert description.max_lines == DESCRIPTION_MAX_LINES > 2
    assert description.overflow == ft.TextOverflow.ELLIPSIS
    assert description.tooltip == description.value
    assert shortcut.value == "Abrir ferramenta →"


def test_home_cards_wrap_title_and_use_the_space_for_description() -> None:
    home = build_home(lambda _tool_id: None)
    cards = _cards(home)

    assert len(cards) == len(TOOLS)
    assert "plugins" not in {tool.id for tool in TOOLS}
    for card in cards:
        _assert_card_without_title_cut(card)


def test_home_uses_four_columns_only_on_wide_windows() -> None:
    for card in _cards(build_home(lambda _tool_id: None)):
        # Sem "xl", de 992 a 1399 px vale o "lg": 3 cartões por linha.
        assert card.col == {"sm": 12, "md": 6, "lg": 4, "xxl": 3}


LONG_NAME = "Vínculo entre agenda, processos, financeiro e clientes do escritório"
LONG_DESCRIPTION = (
    "Cruza a agenda com os processos, o financeiro e os clientes, aponta "
    "pendências de vínculo e gera uma planilha nova com as abas conferidas, "
    "sem tocar nos arquivos originais."
)


def test_plugin_card_with_long_name_and_description_keeps_the_full_text(
    tmp_path: Path,
) -> None:
    manifest = VALID_MANIFEST.replace("Plugin de Teste", LONG_NAME).replace(
        "Plugin usado nos testes.", LONG_DESCRIPTION
    )
    installed_plugin(tmp_path, plugin_id="autor.longo", manifest=manifest)
    home = HomePage(lambda _tool_id: None)

    home.set_plugins(scan_installed(root=tmp_path).valid)

    card = _cards(home.control)[-1]
    _assert_card_without_title_cut(card)
    title, box, _shortcut = _card_parts(card)
    assert title.value == LONG_NAME
    assert box.content.value == LONG_DESCRIPTION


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


def _header(control: ft.Control) -> ft.Container | None:
    """Container mais próximo que envolve o título do Início."""
    content = getattr(control, "content", None)
    children = list(getattr(control, "controls", None) or [])
    if content is not None:
        children.append(content)
    for child in children:
        found = _header(child)
        if found is not None:
            return found
    if isinstance(control, ft.Container) and isinstance(content, ft.Column):
        texts = [item for item in content.controls if isinstance(item, ft.Text)]
        if any(text.value == HOME_TITLE for text in texts):
            return control
    return None


def test_home_header_keeps_clear_of_the_top_menu() -> None:
    home = build_home(lambda _tool_id: None)
    header = _header(home)

    assert header is not None
    assert header.padding.right == theme.TOP_MENU_RESERVE
    # A grade de cartões fica fora da reserva e mantém a largura toda.
    assert not _cards(header)
    assert len(_cards(home)) == len(TOOLS)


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
        assert card.height == CARD_HEIGHT
        card.on_click(None)
    assert sorted(opened) == ["autor.icone", "autor.zeta"]
    assert not (tmp_path / "autor.zeta" / "data" / "imported.txt").exists()
    assert not [name for name in sys.modules if name.startswith(MODULE_PREFIX)]

    home.set_plugins(())

    assert [_card_title(card) for card in _cards(home.control)] == [
        tool.label for tool in TOOLS
    ]
