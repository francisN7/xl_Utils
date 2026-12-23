"""Sobre: versão de fonte única, rodapé clicável, diálogo e links."""

import platform
from pathlib import Path

import flet as ft

import xl_utils
from xl_utils.shared import about
from xl_utils.ui import theme
from xl_utils.ui.components import about_dialog as about_module
from xl_utils.ui.components.about_dialog import AboutDialog
from xl_utils.ui.components.sidebar import Sidebar


class _FakePage:
    def __init__(self, width: int = 1200) -> None:
        self.dialogs: list[ft.AlertDialog] = []
        self.width = width

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.dialogs.append(dialog)

    def pop_dialog(self) -> None:
        self.dialogs.pop()


def _texts(control: object) -> list[str]:
    found: list[str] = []
    if isinstance(control, ft.Text) and isinstance(control.value, str):
        found.append(control.value)
    if isinstance(control, ft.TextButton) and isinstance(control.content, str):
        found.append(control.content)
    for child in getattr(control, "controls", None) or []:
        found.extend(_texts(child))
    content = getattr(control, "content", None)
    if isinstance(content, ft.Control):
        found.extend(_texts(content))
    return found


def _find(control: object, kind: type, label: str) -> ft.Control:
    if isinstance(control, kind) and getattr(control, "content", None) == label:
        return control
    children = list(getattr(control, "controls", None) or [])
    children.extend(getattr(control, "actions", None) or [])
    content = getattr(control, "content", None)
    if isinstance(content, ft.Control):
        children.append(content)
    for child in children:
        found = _find(child, kind, label)
        if found is not None:
            return found
    return None


def _open(opened: list[str] | None = None, width: int = 1200):
    urls = opened if opened is not None else []
    dialog = AboutDialog(opener=lambda url: urls.append(url) or True)
    page = _FakePage(width)
    dialog.open(page)
    return dialog, page, urls


def test_version_has_a_single_source() -> None:
    assert about.app_version() == xl_utils.__version__
    assert about.version_label() == f"xl_Utils {xl_utils.__version__}"
    assert about.runtime_label() == f"Python {platform.python_version()}"


def test_dialog_shows_version_credits_license_and_python() -> None:
    dialog, page, _urls = _open()

    assert page.dialogs == [dialog.dialog]
    texts = _texts(dialog.dialog.content)
    assert f"Versão {xl_utils.__version__}" in texts
    assert about.AUTHOR in texts
    assert about.THEME_CREDIT in texts
    assert about.LICENSE_ID in texts
    assert about.runtime_label() in texts
    assert not any(text.startswith("uv") for text in texts)


def test_github_button_opens_the_repository() -> None:
    dialog, _page, urls = _open()

    button = _find(dialog.dialog, ft.FilledButton, "Abrir no GitHub")
    button.on_click(None)

    assert urls == ["https://github.com/francisN7/xl_Utils"]


def test_license_link_opens_the_license_file() -> None:
    dialog, _page, urls = _open()

    link = _find(dialog.dialog.content, ft.TextButton, about.LICENSE_ID)
    link.on_click(None)

    assert urls == ["https://github.com/francisN7/xl_Utils/blob/main/LICENSE"]


def test_help_link_opens_the_help_page() -> None:
    dialog, _page, urls = _open()

    link = _find(dialog.dialog.content, ft.TextButton, about.HELP_LABEL)
    link.on_click(None)

    assert urls == ["https://francisn7.github.io/xl_Utils/ajuda.html"]
    assert dialog.open_help() is True


def test_help_page_exists_in_the_site() -> None:
    from pathlib import Path

    page = (
        Path(__file__).resolve().parents[1] / "docs" / about.HELP_URL.rsplit("/", 1)[1]
    )
    html = page.read_text(encoding="utf-8")

    for anchor in ("comum", "tratamento", "cnj", "recortar", "mesclar", "plugins"):
        assert f'id="{anchor}"' in html
        assert f'href="#{anchor}"' in html


def test_close_pops_the_dialog() -> None:
    dialog, page, _urls = _open()

    _find(dialog.dialog, ft.TextButton, "Fechar").on_click(None)

    assert page.dialogs == []


def test_width_follows_the_window() -> None:
    wide, _page, _urls = _open(width=1200)
    narrow, _page, _urls = _open(width=300)

    assert wide.dialog.content.width == about_module.DIALOG_WIDTH
    assert narrow.dialog.content.width == about_module.DIALOG_MIN_WIDTH


def test_dialog_uses_the_active_theme() -> None:
    theme.apply("light")

    dialog, _page, _urls = _open()

    link = _find(dialog.dialog.content, ft.TextButton, about.LICENSE_ID)
    assert link.style.color == theme.LIGHT.PURPLE


def test_sidebar_version_opens_about() -> None:
    calls: list[str] = []
    sidebar = Sidebar([], lambda _page_id: None, on_about=lambda: calls.append("about"))

    sidebar._version_button.on_click(None)

    assert calls == ["about"]
    assert about.version_label() in _texts(sidebar._version_button)


def test_plugin_guide_link_points_to_a_file_of_the_repo() -> None:
    relative = about.PLUGIN_GUIDE_URL.removeprefix(f"{about.REPO_URL}/blob/main/")

    assert (Path(__file__).parents[1] / relative).is_file()
