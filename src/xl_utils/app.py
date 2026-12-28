"""Shell do aplicativo: barra lateral, hub inicial e páginas de ferramenta."""

import argparse
import contextlib
from collections.abc import Callable, Sequence
from typing import cast

import flet as ft

from xl_utils.shared import drive_cache, settings
from xl_utils.shared.plugins.install import ScanResult
from xl_utils.ui import plugin_events, responsive, theme
from xl_utils.ui.assets import window_icon
from xl_utils.ui.components.about_dialog import AboutDialog
from xl_utils.ui.components.client_import import ClientImport
from xl_utils.ui.components.sidebar import (
    HOME_ID,
    PLUGIN_PREFIX,
    Sidebar,
    is_compact_width,
)
from xl_utils.ui.components.top_menu import TopMenu
from xl_utils.ui.drive import DriveSession
from xl_utils.ui.pages import FOOTER_PAGES, PAGES, TOOLS
from xl_utils.ui.pages.home import HomePage
from xl_utils.ui.pages.plugin_tool import (
    abort_tool_page,
    plugin_page_of,
    questions_of,
)
from xl_utils.ui.pages.plugins import PluginsPage
from xl_utils.ui.theme import build_theme

# Altura do menu do topo e até onde ele acompanha a rolagem: o bastante para o
# painel aberto também sair da tela.
MENU_TOP = 18
MENU_SCROLL_AWAY = 600


def main(page: ft.Page) -> None:
    """Monta a janela principal."""
    plugin_events.install()
    mode = theme.apply(settings.load_theme())
    drive_cache.reset()
    drive = DriveSession()
    client_import = ClientImport(drive)
    about_dialog = AboutDialog()

    page.title = "xl_Utils"
    page.padding = 0
    page.bgcolor = theme.palette.BACKGROUND
    page.theme_mode = ft.ThemeMode.LIGHT if mode == "light" else ft.ThemeMode.DARK
    page.theme = build_theme("light")
    page.dark_theme = build_theme("dark")
    page.window.width = 1200
    page.window.height = 800
    page.window.min_width = 980
    page.window.min_height = 640
    icon = window_icon()
    if icon is not None:
        page.window.icon = str(icon)

    content = ft.Container(expand=True)
    pages: dict[str, ft.Control] = {}
    pages_by_id = {tool.id: tool for tool in PAGES}
    # Página à vista: id da sidebar, ou o plugin aberto e de onde veio (ADR 0036).
    current = HOME_ID
    plugin_origin = HOME_ID
    # Quanto a tela atual rolou e se o menu está na faixa própria.
    scrolled = 0.0
    top_bar = False

    def use_theme() -> None:
        """Volta a paleta para a desta sessão antes de desenhar.

        A paleta é do processo: no ``--web``, outra aba pode tê-la trocado.
        """
        theme.apply(mode)

    def set_visible(view: ft.Control | None) -> None:
        """Só a página de plugin à vista monta a pergunta e o próprio corpo."""
        for item in plugins.tool_views():
            questions = questions_of(item)
            if questions is not None:
                questions.set_visible(item is view)
        custom = plugin_page_of(view)
        if custom is not None:
            custom.show()

    def leave(then: Callable[[], None]) -> None:
        """Sai da página; com pergunta aberta, confirma e cancela antes."""
        view = None
        if current.startswith("plugin:"):
            view = plugins.open_page(current.removeprefix("plugin:"))
        questions = questions_of(view)
        if questions is None or not questions.asking:
            then()
            return

        def stay() -> None:
            use_theme()
            sidebar.select(current)

        def cancel_and_go() -> None:
            questions.cancel()
            then()

        questions.confirm(
            "Sair desta tela cancela a execução",
            "O plugin está esperando sua resposta. Nenhum arquivo será gravado.",
            stay="Continuar aqui",
            leave="Sair e cancelar",
            on_leave=cancel_and_go,
            # O clique na barra já tinha trocado o destaque: devolve.
            on_stay=stay,
        )

    def move_menu() -> None:
        # O menu não muda de pai (S38): acompanha a rolagem só pelo ``top``.
        top = theme.TOP_BAR_MENU_TOP if top_bar else MENU_TOP - scrolled
        if menu_overlay.top == top:
            return
        menu_overlay.top = top
        with contextlib.suppress(RuntimeError, AssertionError):
            menu_overlay.update()

    def follow_scroll(source: str, event: ft.OnScrollEvent) -> None:
        nonlocal scrolled
        # Sem isto o Flet compara a página inteira a cada evento de rolagem.
        ft.context.disable_auto_update()
        # Inércia da tela anterior pode chegar depois da troca.
        if source == current:
            scrolled = min(max(event.pixels, 0), MENU_SCROLL_AWAY)
            move_menu()

    def rewind() -> None:
        # Janela maior ou lista menor: o Flutter corrige a posição sem avisar, e
        # o menu ficaria fora da tela com o conteúdo no topo. Volta os dois.
        nonlocal scrolled
        if not scrolled:
            return
        view = home.control if current == HOME_ID else plugins.control
        column = cast(ft.Column, cast(ft.Container, view).content)
        page.run_task(column.scroll_to, offset=0)
        scrolled = 0
        move_menu()

    def put_content(view: ft.Control) -> None:
        nonlocal scrolled
        changed = content.content is not view
        content.content = view
        if changed:
            # Tela remontada começa no topo.
            scrolled = 0
            move_menu()

    def show(page_id: str) -> None:
        nonlocal current
        use_theme()
        current = page_id
        if page_id == HOME_ID:
            put_content(home.control)
        else:
            if page_id not in pages:
                pages[page_id] = pages_by_id[page_id].build(drive)
            put_content(pages[page_id])
            if page_id == plugins_page.id:
                plugins.refresh_data()
        content.update()
        set_visible(None)

    def open_tool(tool_id: str) -> None:
        def go() -> None:
            use_theme()
            sidebar.select(tool_id)
            show(tool_id)

        leave(go)

    def handle_select(page_id: str) -> None:
        use_theme()
        # A barra se pintou no clique, antes desta linha: pinta de novo.
        sidebar.select(page_id)
        if page_id.startswith(PLUGIN_PREFIX):
            # Clicar no plugin já aberto não confirma nem recarrega.
            if page_id != current:
                plugin_id = page_id.removeprefix(PLUGIN_PREFIX)
                if plugins.is_swapping(plugin_id):
                    # Antes do ``leave``: não cancela a pergunta de outro à toa.
                    sidebar.select(current)
                    return
                # Pela barra, “Voltar” leva sempre ao Início.
                leave(lambda: open_plugin(plugin_id, HOME_ID))
            return

        def go() -> None:
            use_theme()
            sidebar.select(page_id)
            show(page_id)

        leave(go)

    def open_plugin(plugin_id: str, origin: str) -> None:
        nonlocal current, plugin_origin
        use_theme()
        view = plugins.tool_page(plugin_id)
        if view is None:
            return
        plugin_origin = origin
        current = f"plugin:{plugin_id}"
        sidebar.select(current)
        questions = questions_of(view)
        if questions is not None:
            questions.on_waiting = lambda waiting, item=current: sidebar.set_waiting(
                item, waiting
            )
        put_content(view)
        content.update()
        set_visible(view)

    def plugin_back() -> None:
        open_tool(plugin_origin)

    def plugins_changed(scan: ScanResult) -> None:
        use_theme()
        # No Início a tela é refeita e já nasce no topo.
        if current == plugins_page.id:
            rewind()
        home.set_plugins(scan.valid)
        sidebar.set_plugins(scan.valid)
        if current == HOME_ID:
            show(HOME_ID)
        if not current.startswith("plugin:"):
            return
        plugin_id = current.removeprefix("plugin:")
        if plugin_id not in {item.id for item in scan.valid}:
            open_tool(plugins_page.id)
        elif content.content is not plugins.open_page(plugin_id):
            # Atualizado com a página à vista: ela ainda é a da versão antiga.
            open_plugin(plugin_id, plugin_origin)

    def change_theme(next_mode: str) -> None:
        nonlocal mode
        if next_mode == mode:
            return
        with contextlib.suppress(OSError):
            settings.save_theme(next_mode)
        mapping = theme.color_mapping(mode, next_mode)
        theme.apply(next_mode)
        mode = next_mode
        page.bgcolor = theme.palette.BACKGROUND
        page.theme_mode = ft.ThemeMode.LIGHT if mode == "light" else ft.ThemeMode.DARK
        theme.restyle(sidebar.control, mapping)
        theme.restyle(menu_overlay, mapping)
        top_menu.refresh()
        theme.restyle(home.control, mapping)
        for view in (*pages.values(), *plugins.tool_views()):
            theme.restyle(view, mapping)
        page.update()

    sidebar = Sidebar(
        TOOLS,
        handle_select,
        footer=FOOTER_PAGES,
        theme_mode=mode,
        on_theme_change=change_theme,
        on_about=lambda: about_dialog.open(page),
        compact=is_compact_width(page.width),
    )

    home = HomePage(
        open_tool,
        on_open_plugin=lambda plugin_id: open_plugin(plugin_id, HOME_ID),
        on_scroll=lambda event: follow_scroll(HOME_ID, event),
    )
    plugins_page = pages_by_id["plugins"]
    plugins = PluginsPage(
        drive=drive,
        on_open=lambda plugin_id: open_plugin(plugin_id, plugins_page.id),
        on_back=plugin_back,
        on_change=plugins_changed,
        before_draw=use_theme,
        on_scroll=lambda event: follow_scroll(plugins_page.id, event),
    )
    pages[plugins_page.id] = plugins.control
    home.set_plugins(plugins.scan.valid)
    sidebar.set_plugins(plugins.scan.valid)
    top_menu = TopMenu(drive, importer=client_import)
    menu_overlay = ft.Container(
        content=top_menu.control,
        right=16,
        top=MENU_TOP,
    )
    body = ft.Stack(controls=[content, menu_overlay], expand=True)

    def place_menu(width: float | None) -> None:
        # Em página estreita o menu fica no mesmo lugar e o conteúdo desce para
        # uma faixa só dele (S38): mover o menu de pai dessincroniza o cliente.
        nonlocal top_bar
        bar = top_bar = theme.has_top_bar(width)
        headers = theme.set_menu_band_reserved(not bar)
        stacked = responsive.set_width(width)
        if (content.padding is not None) == bar and not headers and not stacked:
            return
        content.padding = ft.Padding.only(top=theme.TOP_BAR_HEIGHT) if bar else None
        menu_overlay.top = theme.TOP_BAR_MENU_TOP if bar else MENU_TOP - scrolled
        # Só o que está à vista vai ao cliente; cabeçalho fora da tela leva o
        # padding novo quando for montado.
        with contextlib.suppress(RuntimeError, AssertionError):
            body.update()

    def handle_resize(event: ft.PageResizeEvent) -> None:
        # Sidebar, faixa do menu e empilhamento mudam; as páginas não são refeitas.
        sidebar.set_compact(is_compact_width(event.width))
        rewind()
        place_menu(event.width)

    shell = ft.Row(
        controls=[sidebar.control, body],
        expand=True,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    def abort_plugins(_event: object = None) -> None:
        for view in plugins.tool_views():
            abort_tool_page(view)

    page.on_resize = handle_resize
    # Fechar a janela (desktop) ou a aba (web) não pode deixar thread presa.
    page.on_close = abort_plugins
    page.on_disconnect = abort_plugins
    place_menu(page.width)
    page.add(shell)
    show(HOME_ID)


WEB_HOST = "127.0.0.1"
WEB_PORT = 8550


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Lê as opções de linha de comando do app."""
    parser = argparse.ArgumentParser(prog="xl-utils")
    parser.add_argument(
        "--web",
        action="store_true",
        help="Serve a interface no navegador (só para conferência visual).",
    )
    parser.add_argument("--port", type=int, default=WEB_PORT, help="Porta do modo web.")
    return parser.parse_args(argv)


def run(argv: Sequence[str] | None = None) -> None:
    """Inicia o app desktop ou, com ``--web``, serve a mesma UI no navegador."""
    args = parse_args(argv)
    if args.web:
        ft.run(main, view=ft.AppView.WEB_BROWSER, host=WEB_HOST, port=args.port)
    else:
        ft.run(main)
