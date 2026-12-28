import contextlib
import dataclasses
from types import SimpleNamespace

import flet as ft
import pytest
from plugin_helpers import installed_plugin

from xl_utils import app
from xl_utils.shared import settings
from xl_utils.shared.plugins.install import plugins_root
from xl_utils.ui import theme
from xl_utils.ui.components import tool_badge
from xl_utils.ui.components.sidebar import COMPACT_WIDTH, WIDE_WIDTH, Sidebar
from xl_utils.ui.pages import PAGES
from xl_utils.ui.pages.plugins import PluginsPage


def _luminance(color: str) -> float:
    channels = []
    for start in (1, 3, 5):
        value = int(color[start : start + 2], 16) / 255
        channels.append(
            value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
        )
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(foreground: str, background: str) -> float:
    lighter, darker = sorted(
        (_luminance(foreground), _luminance(background)),
        reverse=True,
    )
    return (lighter + 0.05) / (darker + 0.05)


def test_palettes_share_the_same_tokens() -> None:
    assert (
        dataclasses.asdict(theme.DARK).keys() == dataclasses.asdict(theme.LIGHT).keys()
    )


def test_light_palette_is_not_pure_white() -> None:
    assert "#FFFFFF" not in dataclasses.asdict(theme.LIGHT).values()
    assert theme.LIGHT.SURFACE != theme.LIGHT.BACKGROUND


def test_apply_switches_the_active_tokens() -> None:
    theme.apply("light")

    assert theme.LIGHT.BACKGROUND == theme.palette.BACKGROUND
    assert theme.LIGHT.TEXT == theme.palette.TEXT

    theme.apply("dark")

    assert theme.DARK.BACKGROUND == theme.palette.BACKGROUND
    assert theme.DARK.TEXT == theme.palette.TEXT


def test_apply_falls_back_to_dark() -> None:
    assert theme.apply("sepia") == "dark"
    assert theme.DARK.BACKGROUND == theme.palette.BACKGROUND


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_build_theme_uses_the_requested_palette(mode: str) -> None:
    colors = theme.PALETTES[mode]
    built = theme.build_theme(mode)

    assert built.color_scheme.primary == colors.PURPLE
    assert built.color_scheme.surface == colors.SURFACE
    assert built.color_scheme.on_surface == colors.TEXT
    assert built.color_scheme.outline == colors.BORDER


LIGHT_TEXT_PAIRS = [
    ("TEXT", "BACKGROUND"),
    ("TEXT", "BACKGROUND_DEEP"),
    ("TEXT", "SURFACE"),
    ("MUTED", "BACKGROUND"),
    ("MUTED", "BACKGROUND_DEEP"),
    ("MUTED", "SURFACE"),
    ("SUBTLE_TEXT", "BACKGROUND"),
    ("SUBTLE_TEXT", "BACKGROUND_DEEP"),
    ("SUBTLE_TEXT", "SURFACE"),
    ("CHIP_TEXT", "BACKGROUND_DEEP"),
    ("CHIP_TEXT", "SURFACE"),
    ("SECONDARY_TEXT", "BACKGROUND"),
    ("SECONDARY_TEXT", "SURFACE"),
    ("PURPLE", "BACKGROUND"),
    ("PURPLE", "SURFACE"),
    ("PINK", "BACKGROUND"),
    ("GREEN", "BACKGROUND"),
    ("YELLOW", "BACKGROUND"),
    ("RED", "BACKGROUND"),
    ("ERROR_TEXT", "SURFACE"),
    ("ERROR_TEXT", "BACKGROUND_DEEP"),
    ("CYAN", "BACKGROUND"),
    ("ORANGE", "BACKGROUND"),
]


@pytest.mark.parametrize(("foreground", "background"), LIGHT_TEXT_PAIRS)
def test_light_palette_text_meets_aa(foreground: str, background: str) -> None:
    assert (
        _contrast(getattr(theme.LIGHT, foreground), getattr(theme.LIGHT, background))
        >= 4.5
    )


@pytest.mark.parametrize("background", ["BACKGROUND", "BACKGROUND_DEEP", "SURFACE"])
def test_dark_primary_text_meets_aa(background: str) -> None:
    assert _contrast(theme.DARK.TEXT, getattr(theme.DARK, background)) >= 4.5


@pytest.mark.parametrize("background", ["BACKGROUND", "SURFACE"])
def test_dark_secondary_text_meets_aa(background: str) -> None:
    color = theme.DARK.SECONDARY_TEXT
    assert _contrast(color, getattr(theme.DARK, background)) >= 4.5


@pytest.mark.parametrize("background", ["SURFACE", "BACKGROUND_DEEP"])
def test_dark_error_text_meets_aa(background: str) -> None:
    color = theme.DARK.ERROR_TEXT
    assert _contrast(color, getattr(theme.DARK, background)) >= 4.5


def test_sidebar_button_toggles_without_a_restart_prompt() -> None:
    changes: list[str] = []
    sidebar = Sidebar(
        [],
        lambda _page_id: None,
        theme_mode="dark",
        on_theme_change=changes.append,
    )

    assert sidebar._theme_button.content == "Tema claro"
    assert sidebar._theme_button.icon == ft.Icons.LIGHT_MODE
    assert not hasattr(sidebar, "_theme_hint")

    sidebar._toggle_theme()

    assert changes == ["light"]
    assert sidebar._theme_button.content == "Tema escuro"
    assert sidebar._theme_button.icon == ft.Icons.DARK_MODE


def test_restyle_swaps_explicit_colors_and_keeps_the_text() -> None:
    label = ft.Text("conteúdo", color=theme.palette.MUTED)
    log = ft.Text("#282A36", color=theme.palette.SUBTLE_TEXT)
    button = ft.TextButton(
        "Salvar",
        style=ft.ButtonStyle(
            color=theme.palette.SUBTLE_TEXT,
            icon_color=theme.palette.MUTED,
        ),
    )
    card = ft.Container(
        content=ft.Column(controls=[label, log, button]),
        bgcolor=theme.palette.SURFACE,
        border=ft.Border.all(1, theme.palette.BORDER),
    )

    theme.restyle(card, theme.color_mapping("dark", "light"))

    assert label.color == theme.LIGHT.MUTED
    assert log.color == theme.LIGHT.SUBTLE_TEXT
    assert log.value == "#282A36"
    assert card.bgcolor == theme.LIGHT.SURFACE
    assert card.border.top.color == theme.LIGHT.BORDER
    assert button.style.color == theme.LIGHT.SUBTLE_TEXT
    assert button.style.icon_color == theme.LIGHT.MUTED


def test_restyle_rebuilds_borders_instead_of_mutating_them() -> None:
    card = ft.Container(
        bgcolor=theme.palette.SURFACE,
        border=ft.Border.all(1, theme.palette.BORDER),
        border_radius=12,
    )
    original_border = card.border
    original_side = original_border.top

    theme.restyle(card, theme.color_mapping("dark", "light"))

    assert card.border_radius == 12
    assert card.border is not original_border
    assert card.border.top.color == theme.LIGHT.BORDER
    # O Border.all compartilha o mesmo lado; a reconstrução mantém isso.
    assert card.border.top is card.border.left
    # Nada foi mutado no objeto original: o Flet recebe o campo inteiro.
    assert original_side.color == theme.DARK.BORDER


def _find(control: object, kind: type) -> object | None:
    if isinstance(control, kind):
        return control
    content = getattr(control, "content", None)
    if content is not None:
        found = _find(content, kind)
        if found is not None:
            return found
    for child in getattr(control, "controls", None) or []:
        found = _find(child, kind)
        if found is not None:
            return found
    return None


def _colors(value: object, seen: set[int], is_color: bool = False) -> set[str]:
    """Todas as cores da árvore, inclusive as de borda e estilo."""
    if isinstance(value, str):
        return {value.upper()} if is_color and value.startswith("#") else set()
    if isinstance(value, (list, tuple)):
        return set().union(*(_colors(item, seen, is_color) for item in value))
    if not isinstance(value, theme._NODE_TYPES) or id(value) in seen:
        return set()
    seen.add(id(value))
    found: set[str] = set()
    for name in getattr(type(value), "__dataclass_fields__", {}):
        if name.startswith("_") or name in theme._SKIP_FIELDS:
            continue
        child = getattr(value, name, None)
        found |= _colors(child, seen, name in theme._COLOR_FIELDS)
    return found


def _only(palette: theme.Palette) -> set[str]:
    """Cores que só existem em ``palette``."""
    other = theme.LIGHT if palette is theme.DARK else theme.DARK
    values = {value.upper() for value in dataclasses.asdict(palette).values()}
    return values - {value.upper() for value in dataclasses.asdict(other).values()}


class _FakeWindow(SimpleNamespace):
    width = 0
    height = 0
    min_width = 0
    min_height = 0


class _FakePage:
    def __init__(self) -> None:
        self.window = _FakeWindow()
        self.width: float | None = None
        self.added: list[ft.Control] = []
        self.updates = 0
        self.tasks: list = []

    def run_task(self, handler, *_args: object, **_kwargs: object) -> None:
        self.tasks.append(handler)

    def add(self, *controls: ft.Control) -> None:
        self.added.extend(controls)

    def update(self, *_args: object) -> None:
        self.updates += 1


def test_main_toggles_the_theme_live(monkeypatch: pytest.MonkeyPatch) -> None:
    saved: list[str] = []

    monkeypatch.setattr(settings, "load_theme", lambda: "dark")
    monkeypatch.setattr(settings, "save_theme", saved.append)
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)

    page = _FakePage()
    app.main(page)

    row = page.added[0]
    sidebar_control = row.controls[0]
    button = _find(sidebar_control, ft.TextButton)
    assert isinstance(button, ft.TextButton)

    assert page.theme_mode == ft.ThemeMode.DARK
    assert sidebar_control.bgcolor == theme.DARK.BACKGROUND_DEEP

    button.on_click(None)

    assert saved == ["light"]
    assert page.theme_mode == ft.ThemeMode.LIGHT
    assert page.bgcolor == theme.LIGHT.BACKGROUND
    assert sidebar_control.bgcolor == theme.LIGHT.BACKGROUND_DEEP
    assert button.content == "Tema escuro"

    button.on_click(None)

    assert saved == ["light", "dark"]
    assert page.theme_mode == ft.ThemeMode.DARK
    assert sidebar_control.bgcolor == theme.DARK.BACKGROUND_DEEP
    assert button.content == "Tema claro"


def test_main_switches_the_sidebar_rail_on_resize(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "load_theme", lambda: "dark")
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)

    page = _FakePage()
    page.width = 375
    app.main(page)
    sidebar_control = page.added[0].controls[0]

    assert sidebar_control.width == COMPACT_WIDTH

    page.on_resize(SimpleNamespace(width=1440, height=900))
    assert sidebar_control.width == WIDE_WIDTH

    page.on_resize(SimpleNamespace(width=800, height=900))
    assert sidebar_control.width == COMPACT_WIDTH


def test_menu_band_follows_the_reserve_even_when_built_later() -> None:
    header = theme.menu_band(ft.Container(padding=ft.Padding.only(bottom=16)))
    assert header.padding.right == theme.TOP_MENU_RESERVE
    assert header.padding.bottom == 16

    assert theme.set_menu_band_reserved(False) == [header]
    assert header.padding.right == 0
    assert header.padding.bottom == 16
    assert theme.set_menu_band_reserved(False) == []

    later = theme.menu_band(ft.Container())
    assert later.padding.right == 0

    theme.set_menu_band_reserved(True)
    assert header.padding.right == theme.TOP_MENU_RESERVE
    assert later.padding.right == theme.TOP_MENU_RESERVE


def test_top_bar_breakpoint() -> None:
    assert theme.has_top_bar(375)
    assert not theme.has_top_bar(theme.TOP_BAR_BREAKPOINT)
    assert not theme.has_top_bar(800)
    assert not theme.has_top_bar(None)


def _header_padding(page: _FakePage) -> int:
    home_header = _find_tagged_header(page.added[0].controls[1].controls[0])
    return home_header.padding.right


def _find_tagged_header(root: ft.Control) -> ft.Container:
    alive = [ref() for ref in theme._menu_bands]
    for item in alive:
        if item is not None and _contains(root, item):
            return item
    raise AssertionError("cabeçalho com reserva não encontrado")


def _contains(control: object, target: object) -> bool:
    if control is target:
        return True
    content = getattr(control, "content", None)
    if isinstance(content, ft.Control) and _contains(content, target):
        return True
    return any(
        _contains(child, target) for child in getattr(control, "controls", None) or []
    )


def test_main_moves_the_content_below_the_top_menu_when_narrow(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "load_theme", lambda: "dark")
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)
    monkeypatch.setattr(ft.Stack, "update", lambda _self: None)

    page = _FakePage()
    page.width = 375
    app.main(page)
    body = page.added[0].controls[1]
    content, menu_overlay = body.controls
    menu = menu_overlay.content

    assert isinstance(menu, ft.MenuBar)
    assert content.padding.top == theme.TOP_BAR_HEIGHT
    assert menu_overlay.top == theme.TOP_BAR_MENU_TOP
    assert _header_padding(page) == 0

    page.on_resize(SimpleNamespace(width=800, height=900))

    assert content.padding is None
    assert menu_overlay.top == 18
    assert menu_overlay.content is menu
    assert _header_padding(page) == theme.TOP_MENU_RESERVE

    page.on_resize(SimpleNamespace(width=500, height=900))

    assert content.padding.top == theme.TOP_BAR_HEIGHT
    assert menu_overlay.content is menu
    assert _header_padding(page) == 0


def test_each_session_draws_with_its_own_palette(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S50: tema trocado em outra aba não vaza para as telas montadas depois."""
    installed_plugin(plugins_root())
    monkeypatch.setattr(settings, "load_theme", lambda: "light")
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)

    page = _FakePage()
    app.main(page)
    shell = page.added[0]
    sidebar_control, body = shell.controls

    for label in ("Recortar Planilha", "Plugins", "Início"):
        theme.apply("dark")  # o que a outra aba faz no processo
        item = _sidebar_item(sidebar_control, label)
        item.on_click(None)

        found = _colors(sidebar_control, set()) | _colors(body, set())
        assert not found & _only(theme.DARK), label
        assert found & _only(theme.LIGHT), label


def _sidebar_item(control: object, label: str) -> ft.Container:
    """Item clicável da barra com o rótulo dado."""
    row = getattr(control, "content", None)
    clickable = getattr(control, "on_click", None) is not None
    if clickable and any(
        isinstance(child, ft.Text) and child.value == label
        for child in getattr(row, "controls", [])
    ):
        assert isinstance(control, ft.Container)
        return control
    for child in [row, *(getattr(control, "controls", None) or [])]:
        if child is not None:
            with contextlib.suppress(LookupError):
                return _sidebar_item(child, label)
    raise LookupError(label)


def test_light_start_and_theme_switch_leave_no_old_color(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S50: abrir no claro e trocar o tema não mistura paletas em página alguma."""
    installed_plugin(plugins_root())
    monkeypatch.setattr(settings, "load_theme", lambda: "light")
    monkeypatch.setattr(settings, "save_theme", lambda _mode: None)
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)

    page = _FakePage()
    app.main(page)
    sidebar_control, body = page.added[0].controls
    button = _find(sidebar_control, ft.TextButton)
    assert isinstance(button, ft.TextButton)
    labels = ("Início", *(tool.label for tool in PAGES))

    for current, old in ((theme.LIGHT, theme.DARK), (theme.DARK, theme.LIGHT)):
        for label in labels:
            _sidebar_item(sidebar_control, label).on_click(None)
            found = _colors(sidebar_control, set()) | _colors(body, set())
            assert not found & _only(old), label
            assert found & _only(current), label
        button.on_click(None)


def test_redraws_outside_navigation_use_the_session_palette(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S50: plugin aberto, clicado de novo e lista relida não herdam outra aba."""
    plugin = installed_plugin(plugins_root())
    pages: list[PluginsPage] = []
    original = PluginsPage.__init__

    def keep(self: PluginsPage, **kwargs: object) -> None:
        original(self, **kwargs)  # type: ignore[arg-type]
        pages.append(self)

    monkeypatch.setattr(PluginsPage, "__init__", keep)
    monkeypatch.setattr(settings, "load_theme", lambda: "light")
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)

    page = _FakePage()
    app.main(page)
    sidebar_control, body = page.added[0].controls

    def assert_light(step: str) -> None:
        found = _colors(sidebar_control, set()) | _colors(body, set())
        assert not found & _only(theme.DARK), step

    for step in ("abrir o plugin", "clicar de novo"):
        theme.apply("dark")
        _sidebar_item(sidebar_control, plugin.name).on_click(None)
        assert_light(step)

    _sidebar_item(sidebar_control, "Plugins").on_click(None)
    theme.apply("dark")
    pages[0].read()
    assert_light("reler a lista")


def test_main_updates_the_body_when_only_the_stacking_changes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "load_theme", lambda: "dark")
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)
    updates: list[ft.Stack] = []
    monkeypatch.setattr(ft.Stack, "update", lambda self: updates.append(self))

    page = _FakePage()
    page.width = 850
    app.main(page)
    updates.clear()

    # 850 para 750 cruza o corte de Plugins sem cruzar o da faixa do menu.
    page.on_resize(SimpleNamespace(width=750, height=900))
    assert len(updates) == 1

    page.on_resize(SimpleNamespace(width=740, height=900))
    assert len(updates) == 1


@pytest.mark.parametrize("name", ["dark", "light"])
def test_badge_text_meets_aa(name: str) -> None:
    palette = theme.PALETTES[name]
    for look in tool_badge._LOOKS.values():
        ratio = _contrast(
            getattr(palette, look.color), getattr(palette, look.background)
        )
        assert ratio >= 4.5, (name, look)


def _sidebar_item(control: object, label: str) -> ft.Container:
    """Item clicável da barra lateral com esse rótulo."""
    row = getattr(getattr(control, "content", None), "controls", None) or []
    clickable = isinstance(control, ft.Container) and control.on_click
    if clickable and len(row) == 2 and getattr(row[1], "value", None) == label:
        return control
    children = [getattr(control, "content", None)]
    children += getattr(control, "controls", None) or []
    for child in children:
        if isinstance(child, ft.Control):
            try:
                return _sidebar_item(child, label)
            except LookupError:
                pass
    raise LookupError(label)


def test_main_menu_follows_the_page_scroll(monkeypatch: pytest.MonkeyPatch) -> None:
    """S69: o botão da conta rola com o Início e Plugins, sem cobrir cartão."""
    monkeypatch.setattr(settings, "load_theme", lambda: "dark")
    monkeypatch.setattr(ft.Container, "update", lambda _self: None)
    monkeypatch.setattr(ft.Stack, "update", lambda _self: None)
    handlers: list = []
    original = app.HomePage

    def spy_home(*args, **kwargs):
        handlers.append(kwargs["on_scroll"])
        return original(*args, **kwargs)

    monkeypatch.setattr(app, "HomePage", spy_home)
    original_plugins = app.PluginsPage
    stale: list = []

    def spy_plugins(*args, **kwargs):
        stale.append(kwargs["on_scroll"])
        return original_plugins(*args, **kwargs)

    monkeypatch.setattr(app, "PluginsPage", spy_plugins)
    page = _FakePage()
    page.width = 1200
    app.main(page)
    _content, menu_overlay = page.added[0].controls[1].controls
    scroll = handlers[0]

    scroll(SimpleNamespace(pixels=40))
    assert menu_overlay.top == app.MENU_TOP - 40

    # Inércia de outra tela não mexe no menu desta.
    stale[0](SimpleNamespace(pixels=90))
    assert menu_overlay.top == app.MENU_TOP - 40

    scroll(SimpleNamespace(pixels=900))
    assert menu_overlay.top == app.MENU_TOP - app.MENU_SCROLL_AWAY

    scroll(SimpleNamespace(pixels=-20))
    assert menu_overlay.top == app.MENU_TOP

    # Mudar a janela volta a tela e o menu ao topo.
    scroll(SimpleNamespace(pixels=900))
    page.on_resize(SimpleNamespace(width=1200, height=1400))
    assert menu_overlay.top == app.MENU_TOP
    assert [task.__name__ for task in page.tasks] == ["scroll_to"]

    # Trocar de tela traz o menu de volta: ela começa no topo.
    scroll(SimpleNamespace(pixels=900))
    footer = _sidebar_item(page.added[0].controls[0], "Plugins")
    footer.on_click(None)
    assert menu_overlay.top == app.MENU_TOP
    stale[0](SimpleNamespace(pixels=40))
    assert menu_overlay.top == app.MENU_TOP - 40

    page.on_resize(SimpleNamespace(width=500, height=900))
    assert menu_overlay.top == theme.TOP_BAR_MENU_TOP
    scroll(SimpleNamespace(pixels=40))
    assert menu_overlay.top == theme.TOP_BAR_MENU_TOP
