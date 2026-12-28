"""Paletas Dracula (escura) e clara, e o tema Flet construído a partir delas."""

import contextlib
import dataclasses
import weakref

import flet as ft


@dataclasses.dataclass(frozen=True, slots=True)
class Palette:
    """Um campo por token de cor; a UI lê sempre ``theme.palette.TOKEN``."""

    BACKGROUND: str
    BACKGROUND_DEEP: str
    SURFACE: str
    BORDER: str
    TEXT: str
    MUTED: str
    SECONDARY_TEXT: str
    SUBTLE_TEXT: str
    CHIP_TEXT: str
    PURPLE: str
    PINK: str
    GREEN: str
    YELLOW: str
    RED: str
    ERROR_TEXT: str
    CYAN: str
    ORANGE: str
    SUCCESS_BG: str
    SUCCESS_BORDER: str
    ERROR_BG: str
    INFO_BG: str
    SELECTED_BG: str
    ICON_BG: str


DARK = Palette(
    BACKGROUND="#282A36",
    BACKGROUND_DEEP="#21222C",
    SURFACE="#343746",
    BORDER="#44475A",
    TEXT="#F8F8F2",
    MUTED="#6272A4",
    SECONDARY_TEXT="#95A4D4",
    SUBTLE_TEXT="#C9CBDC",
    CHIP_TEXT="#B8BCD0",
    PURPLE="#BD93F9",
    PINK="#FF79C6",
    GREEN="#50FA7B",
    YELLOW="#F1FA8C",
    RED="#FF5555",
    # Texto de erro sobre cartão: o RED não chega a 4,5:1 ali.
    ERROR_TEXT="#FF7B7B",
    CYAN="#8BE9FD",
    ORANGE="#FFB86C",
    SUCCESS_BG="#22342A",
    SUCCESS_BORDER="#2C4A38",
    ERROR_BG="#3A2428",
    INFO_BG="#1F3438",
    SELECTED_BG="#2D2A47",
    ICON_BG="#332B45",
)

# Variante clara do Dracula (Alucard): creme quente, sem branco puro.
LIGHT = Palette(
    BACKGROUND="#F2EEE1",
    BACKGROUND_DEEP="#E9E4D4",
    SURFACE="#FBF7E9",
    BORDER="#D7D0BC",
    TEXT="#1F1F1F",
    MUTED="#6C664B",
    # Um tom ao lado do MUTED: a troca de tema mapeia por valor.
    SECONDARY_TEXT="#6C664A",
    SUBTLE_TEXT="#4B4636",
    # Hex próprio: a troca de tema mapeia por valor e precisa ser injetiva.
    CHIP_TEXT="#4A4537",
    PURPLE="#644AC9",
    PINK="#A3144D",
    GREEN="#14710A",
    YELLOW="#75600F",
    RED="#B02A1C",
    ERROR_TEXT="#A8281B",
    CYAN="#036A96",
    ORANGE="#A34D14",
    SUCCESS_BG="#E6F2DB",
    SUCCESS_BORDER="#A9C79A",
    ERROR_BG="#F8E3DD",
    INFO_BG="#E1EEF2",
    SELECTED_BG="#E7E1F5",
    ICON_BG="#ECE6F8",
)

PALETTES: dict[str, Palette] = {"dark": DARK, "light": LIGHT}
DEFAULT_MODE = "dark"

# Paleta ativa: apply() troca o objeto antes de a UI ser montada.
palette: Palette = DARK

# Menor tamanho usado na UI: dicas, contadores, logs e células da tabela.
FONT_XS = 12
FONT_SM = 13
FONT_MD = 15
FONT_TITLE = 24
FONT_HERO = 26

# Faixa que os cabeçalhos das páginas deixam livre à direita para o painel de
# perfil do Drive (avatar + nome de até 16 caracteres + seta).
TOP_MENU_RESERVE = 220
# Abaixo desta largura de página o conteúdo desce e deixa o menu do topo numa
# faixa própria, e os cabeçalhos deixam de reservar a faixa à direita (S38).
TOP_BAR_BREAKPOINT = 600
# Altura da faixa do menu no topo do conteúdo e posição do menu dentro dela.
TOP_BAR_HEIGHT = 56
TOP_BAR_MENU_TOP = 10

# Barra lateral: larga, trilho de ícones e a largura de página que os separa (S38).
SIDEBAR_WIDTH = 260
SIDEBAR_COMPACT_WIDTH = 72
SIDEBAR_COMPACT_BREAKPOINT = 900

_menu_band_reserved = True
_menu_bands: list[weakref.ref[ft.Container]] = []


def has_top_bar(width: float | None) -> bool:
    """Diz se a página é estreita o bastante para o menu do topo em faixa própria."""
    return width is not None and width < TOP_BAR_BREAKPOINT


def is_compact_width(width: float | None) -> bool:
    """Diz se a página é estreita o bastante para o trilho de ícones."""
    return width is not None and width < SIDEBAR_COMPACT_BREAKPOINT


def space_beside_sidebar(width: float) -> float:
    """Largura que sobra da janela depois da barra lateral."""
    bar = SIDEBAR_COMPACT_WIDTH if is_compact_width(width) else SIDEBAR_WIDTH
    return width - bar


def menu_band(container: ft.Container) -> ft.Container:
    """Marca um cabeçalho que reserva `TOP_MENU_RESERVE` à direita.

    A reserva acompanha `set_menu_band_reserved`, inclusive em cabeçalho montado
    depois da troca ou fora da tela (tela cheia da prévia, página não aberta).
    """
    _menu_bands.append(weakref.ref(container))
    _apply_menu_band(container)
    return container


def set_menu_band_reserved(reserved: bool) -> list[ft.Container]:
    """Liga ou desliga a reserva nos cabeçalhos vivos e devolve os alterados."""
    global _menu_band_reserved
    if reserved == _menu_band_reserved:
        return []
    _menu_band_reserved = reserved
    _menu_bands[:] = [ref for ref in _menu_bands if ref() is not None]
    changed = [item for ref in _menu_bands if (item := ref()) is not None]
    for container in changed:
        _apply_menu_band(container)
    return changed


def _apply_menu_band(container: ft.Container) -> None:
    padding = container.padding
    if not isinstance(padding, ft.Padding):
        padding = ft.Padding.only()
    right = TOP_MENU_RESERVE if _menu_band_reserved else 0
    container.padding = dataclasses.replace(padding, right=right)


def apply(mode: str) -> str:
    """Ativa a paleta de ``mode`` e devolve o modo efetivo (escuro no fallback)."""
    active = mode if mode in PALETTES else DEFAULT_MODE
    global palette
    palette = PALETTES[active]
    return active


# Campos que carregam cor numa cor ou num estilo do Flet.
_COLOR_FIELDS = frozenset(
    {
        "active_color",
        "active_track_color",
        "bgcolor",
        "border_color",
        "check_color",
        "color",
        "colors",
        "cursor_color",
        "divider_color",
        "fill_color",
        "focus_color",
        "focused_border_color",
        "heading_row_color",
        "hover_color",
        "icon_color",
        "inactive_color",
        "inactive_track_color",
        "indicator_color",
        "overlay_color",
        "selection_color",
        "shadow_color",
        "surface_tint_color",
        "thumb_color",
        "track_color",
    }
)

# Nunca percorrer dados de aplicação: um log pode conter um hex como texto.
_SKIP_FIELDS = frozenset({"data", "key"})

# Só descemos por controles e estilos; medidas, alinhamentos e enums ficam de fora.
_NODE_TYPES = (
    ft.Control,
    ft.Gradient,
    ft.TextStyle,
    ft.ButtonStyle,
    ft.Border,
    ft.BorderSide,
)


def color_mapping(old_mode: str, new_mode: str) -> dict[str, str]:
    """Mapeia as cores da paleta antiga para os tokens da nova."""
    old = PALETTES.get(old_mode, DARK)
    new = PALETTES.get(new_mode, DARK)
    return {
        getattr(old, field.name).upper(): getattr(new, field.name)
        for field in dataclasses.fields(Palette)
    }


def restyle(control: object, mapping: dict[str, str]) -> None:
    """Recolore a árvore já montada, preservando estado, textos e estrutura."""
    _restyle_value(control, mapping, {})


def _restyle_value(
    value: object,
    mapping: dict[str, str],
    memo: dict[int, object],
    *,
    is_color: bool = False,
) -> object:
    if isinstance(value, str):
        return mapping.get(value.upper(), value) if is_color else value
    if isinstance(value, (bool, int, float, bytes)) or value is None:
        return value
    if isinstance(value, (list, tuple)):
        items = [
            _restyle_value(item, mapping, memo, is_color=is_color) for item in value
        ]
        return tuple(items) if isinstance(value, tuple) else items
    if isinstance(value, dict):
        for key, item in value.items():
            value[key] = _restyle_value(item, mapping, memo)
        return value
    if not isinstance(value, _NODE_TYPES):
        return value

    identity = id(value)
    if identity in memo:
        return memo[identity]
    # Guarda contra ciclos enquanto a subárvore ainda está sendo percorrida.
    memo[identity] = value

    fields = getattr(type(value), "__dataclass_fields__", None)
    if not fields:
        return value

    updates: dict[str, object] = {}
    for name in fields:
        if name.startswith("_") or name in _SKIP_FIELDS:
            continue
        current = getattr(value, name, None)
        updated = _restyle_value(
            current,
            mapping,
            memo,
            is_color=name in _COLOR_FIELDS,
        )
        if updated is not current:
            updates[name] = updated

    if not updates:
        return value

    if isinstance(value, ft.Control):
        for name, updated in updates.items():
            with contextlib.suppress(AttributeError, TypeError):
                setattr(value, name, updated)
        return value

    # Tipos de valor (Border, BorderSide, TextStyle, ButtonStyle, Gradient) são
    # trocados inteiros. Mutar BorderSide no lugar faz o Flet mandar um patch
    # parcial e o Container perde o border_radius ao vivo.
    with contextlib.suppress(TypeError):
        rebuilt = dataclasses.replace(value, **updates)
        memo[identity] = rebuilt
        return rebuilt
    return value


def build_theme(mode: str = DEFAULT_MODE) -> ft.Theme:
    """Devolve o tema Flet da paleta pedida."""
    colors = PALETTES.get(mode, DARK)
    return ft.Theme(
        use_material3=True,
        color_scheme=ft.ColorScheme(
            primary=colors.PURPLE,
            on_primary=colors.BACKGROUND_DEEP,
            secondary=colors.PINK,
            on_secondary=colors.BACKGROUND_DEEP,
            surface=colors.SURFACE,
            on_surface=colors.TEXT,
            surface_container=colors.BACKGROUND,
            surface_container_high=colors.SURFACE,
            surface_container_highest=colors.BORDER,
            outline=colors.BORDER,
            outline_variant=colors.BORDER,
            error=colors.RED,
            on_error=colors.BACKGROUND_DEEP,
        ),
    )
