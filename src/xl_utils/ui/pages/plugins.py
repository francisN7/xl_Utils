"""Área “Plugins”: lista, instalação e remoção; guarda a página de cada plugin.

A página do plugin é mostrada pelo app, fora desta área (ADR 0036).
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from pathlib import Path
from typing import cast

import flet as ft

from xl_utils import __version__
from xl_utils.core.plugins.api_version import API_MINOR, API_VERSION, api_label
from xl_utils.core.plugins.errors import PluginError
from xl_utils.core.plugins.manifest import validate_id
from xl_utils.core.plugins.package import (
    DEFAULT_LIMITS,
    PackageInfo,
    inspect_package,
    verify_sidecar,
)
from xl_utils.shared.about import PLUGIN_GUIDE_URL
from xl_utils.shared.plugins.backups import has_data, save_data
from xl_utils.shared.plugins.install import (
    InstalledPlugin,
    InvalidPlugin,
    ScanResult,
    install_package,
    is_junction,
    plugins_root,
    recorded_version,
    scan_installed,
    uninstall_plugin,
)
from xl_utils.shared.plugins.loader import PluginLoader
from xl_utils.shared.system import open_folder, open_url
from xl_utils.ui import responsive, theme
from xl_utils.ui.components import plugin_cards
from xl_utils.ui.drive import DriveSession
from xl_utils.ui.pages.plugin_tool import (
    abort_tool_page,
    build_plugin_page,
    tool_busy,
)

ARCHIVE_EXTENSIONS = ["xz", "txz"]
DIALOG_WIDTH = 520
DIALOG_MIN_WIDTH = 240
DIALOG_MARGIN = 80
# Abaixo disto os botões do topo espremem o texto e descem (S69).
HEADER_BREAKPOINT = 981


def _stack_header(row: ft.Row, narrow: bool) -> None:
    """Abaixo de ``HEADER_BREAKPOINT`` o texto toma a linha e os botões descem."""
    text = row.controls[0]
    assert isinstance(text, ft.Column)
    row.wrap = narrow
    text.expand = None if narrow else True
    text.width = responsive.FULL_WIDTH if narrow else None


def _stack_header_buttons(row: ft.Row, narrow: bool) -> None:
    """Na janela estreita os botões vão um por linha, na largura toda."""
    for button in row.controls[1:]:
        assert isinstance(button, ft.FilledButton | ft.OutlinedButton)
        button.width = responsive.FULL_WIDTH if narrow else None


class PluginsPage:
    """Lista os plugins instalados e monta a página de cada um sob demanda.

    ``on_open(id)`` pede ao app que mostre a página do plugin; ``on_back`` é o
    “← Voltar” dessa página; ``on_change(scan)`` avisa que a lista mudou.
    """

    def __init__(
        self,
        *,
        loader: PluginLoader | None = None,
        drive: DriveSession | None = None,
        root: Path | None = None,
        on_open: Callable[[str], None] | None = None,
        on_back: Callable[[], None] | None = None,
        on_change: Callable[[ScanResult], None] | None = None,
        backups_root: Path | None = None,
        opener: Callable[[str], bool] = open_url,
        before_draw: Callable[[], None] | None = None,
        on_scroll: Callable[[ft.OnScrollEvent], None] | None = None,
    ) -> None:
        self._before_draw = before_draw
        self._on_scroll = on_scroll
        self._scrolled = 0.0
        self._loader = loader or PluginLoader()
        self._drive = drive
        self._root = root
        self._on_open = on_open
        self._on_back = on_back
        self._on_change = on_change
        self._tool_pages: dict[str, ft.Control] = {}
        self._picker = ft.FilePicker()
        self._picker_attached = False
        self._busy = False
        self._swapping: str | None = None
        self._backups_root = backups_root
        self._open_url = opener
        # Resultado de salvar os dados, por pasta: fica no cartão.
        self._saves: dict[Path, tuple[str, str]] = {}

        self._scan: ScanResult = scan_installed(root=root)
        self._notice = ft.Text("", size=theme.FONT_SM, color=theme.palette.GREEN)
        self._list = ft.Column(spacing=12)
        self._install_button = ft.FilledButton(
            "Instalar plugin",
            icon=ft.Icons.ADD,
            on_click=self._install_clicked,
        )
        self.control = self._build_list()
        self._render_list()

    # --- leitura e ações sem UI -------------------------------------------

    @property
    def scan(self) -> ScanResult:
        """Último resultado da descoberta, sem importar código."""
        return self._scan

    @property
    def cached_ids(self) -> tuple[str, ...]:
        """IDs com página montada (o estado da tela vive nelas)."""
        return tuple(self._tool_pages)

    def tool_views(self) -> tuple[ft.Control, ...]:
        """Páginas montadas, para a troca de tema."""
        return tuple(self._tool_pages.values())

    def open_page(self, plugin_id: str) -> ft.Control | None:
        """Página já montada do plugin; não monta outra."""
        return self._tool_pages.get(plugin_id)

    def is_swapping(self, plugin_id: str) -> bool:
        """O plugin está sendo atualizado e não pode ser aberto."""
        return plugin_id == self._swapping

    def refresh_data(self) -> None:
        """Redesenha os cartões: o plugin pode ter criado dados ao rodar."""
        self._render_list()

    def read(self) -> ScanResult:
        """Relê a pasta de plugins, atualiza a lista e avisa o app."""
        self._scan = scan_installed(root=self._root)
        # Plugin que sumiu ou quebrou no disco não pode deixar pergunta presa.
        valid = {item.id for item in self._scan.valid}
        for plugin_id in set(self._tool_pages) - valid:
            abort_tool_page(self._tool_pages.pop(plugin_id))
        self._render_list()
        if self._on_change is not None:
            self._on_change(self._scan)
        return self._scan

    def prepare(self, archive: Path) -> PackageInfo:
        """Confere sidecar e pacote antes de mostrar a confirmação."""
        verify_sidecar(archive)
        return inspect_package(
            archive,
            limits=DEFAULT_LIMITS,
            app_version=__version__,
        )

    def install(self, archive: Path) -> InstalledPlugin:
        """Instala um pacote conferido e atualiza a lista."""
        plugin = self._install_files(archive)
        self._after_change(plugin.id)
        return plugin

    def remove(self, plugin_id: str) -> None:
        """Remove o plugin (com ``data/``) e invalida o módulo carregado."""
        uninstall_plugin(plugin_id, root=self._root)
        self._after_change(plugin_id)

    def _install_files(
        self, archive: Path, *, replace: bool = False
    ) -> InstalledPlugin:
        """Só o disco: seguro para rodar fora da UI thread."""
        return install_package(
            archive,
            root=self._root,
            app_version=__version__,
            replace=replace,
        )

    def _after_change(self, plugin_id: str) -> None:
        """Invalida o módulo e a página e relê a lista (só na UI thread).

        ``read()`` dá ``update()`` e avisa o app, que refaz o Início: fora do
        loop isso dessincroniza o Flet (cartão duplicado, ``IndexError``).
        """
        self._loader.forget(plugin_id)
        self._saves.pop((self._root or plugins_root()) / plugin_id, None)
        abort_tool_page(self._tool_pages.pop(plugin_id, None))
        self.read()

    def tool_page(self, plugin_id: str) -> ft.Control | None:
        """Página do plugin válido, montada uma vez; ``None`` se não existe.

        Aqui só se lê o manifesto. O código carrega no primeiro Executar (ADR
        0024) ou, com ``[ui] page``, quando a página fica à vista (ADR 0044).
        Plugin sendo atualizado também dá ``None``, mesmo já montado.
        """
        if plugin_id == self._swapping:
            return None
        page = self._tool_pages.get(plugin_id)
        if page is not None:
            return page
        plugin = next(
            (item for item in self._scan.valid if item.id == plugin_id),
            None,
        )
        if plugin is None:
            return None
        page = build_plugin_page(
            plugin,
            loader=self._loader,
            drive=self._drive,
            on_back=self._on_back,
        )
        self._tool_pages[plugin_id] = page
        return page

    def open_plugin(self, plugin_id: str) -> None:
        """Pede ao app que mostre a página de um plugin válido."""
        if not any(item.id == plugin_id for item in self._scan.valid):
            self._fail("Plugin não encontrado", f"Releia a lista: {plugin_id}.")
            return
        self._notice.value = ""
        if self._on_open is not None:
            self._on_open(plugin_id)

    # --- UI: lista --------------------------------------------------------

    def _build_list(self) -> ft.Control:
        header = theme.menu_band(
            ft.Container(
                # Guia fora da linha: a coluna do texto é estreita demais para ele.
                content=ft.Column(
                    controls=[
                        responsive.register(
                            responsive.register(
                                ft.Row(
                                    controls=[
                                        ft.Column(
                                            controls=[
                                                ft.Text(
                                                    "Plugins",
                                                    size=theme.FONT_TITLE,
                                                    weight=ft.FontWeight.BOLD,
                                                ),
                                                ft.Text(
                                                    "Ferramentas locais instaladas em "
                                                    f"{self._root or plugins_root()}. "
                                                    "Instalar é confiar no "
                                                    "código: as permissões são avisos, "
                                                    "não sandbox.",
                                                    size=theme.FONT_SM,
                                                    color=theme.palette.SECONDARY_TEXT,
                                                ),
                                            ],
                                            spacing=2,
                                            expand=True,
                                        ),
                                        ft.OutlinedButton(
                                            "Abrir pasta",
                                            icon=ft.Icons.FOLDER_OPEN,
                                            on_click=lambda _event: self._open_folder(
                                                self._root or plugins_root()
                                            ),
                                        ),
                                        self._install_button,
                                    ],
                                    spacing=10,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                HEADER_BREAKPOINT,
                                _stack_header,
                            ),
                            plugin_cards.PLUGINS_BREAKPOINT,
                            _stack_header_buttons,
                        ),
                        plugin_cards.guide_card(
                            api_label(API_VERSION, API_MINOR),
                            on_open=self._open_guide,
                        ),
                    ],
                    spacing=8,
                ),
                padding=ft.Padding.only(bottom=16, right=theme.TOP_MENU_RESERVE),
            )
        )
        return ft.Container(
            content=ft.Column(
                controls=[header, self._notice, self._list],
                spacing=12,
                expand=True,
                scroll=ft.ScrollMode.HIDDEN,
                on_scroll=self._follow_scroll,
            ),
            padding=24,
            expand=True,
        )

    def _render_list(self) -> None:
        if self._before_draw is not None:
            self._before_draw()
        cards: list[ft.Control] = [
            self._plugin_card(plugin) for plugin in self._scan.valid
        ]
        cards.extend(self._invalid_card(item) for item in self._scan.invalid)
        if not cards:
            cards.append(plugin_cards.empty_list())
        self._list.controls = cards
        self._refresh()

    def _plugin_card(self, plugin: InstalledPlugin) -> ft.Control:
        return plugin_cards.plugin_card(
            plugin,
            has_data=has_data(plugin.path),
            status=self._saves.get(plugin.path),
            on_save=self._save_plugin_clicked,
            on_open=lambda item: self.open_plugin(item.id),
            on_folder=self._open_folder,
            on_remove=lambda item: self._remove_clicked(item.id, item.name),
        )

    def _invalid_card(self, item: InvalidPlugin) -> ft.Control:
        return plugin_cards.invalid_card(
            item.path,
            item.code,
            item.message,
            has_data=has_data(item.path),
            status=self._saves.get(item.path),
            on_folder=self._open_folder,
            on_save=self._save_broken_clicked,
            on_remove=(
                (lambda path: self._remove_clicked(path.name, path.name))
                if _removable(item.path)
                else None
            ),
        )

    # --- UI: instalar -----------------------------------------------------

    def _install_clicked(self, _event=None) -> None:
        page = self._page()
        if page is None or self._busy:
            return
        self._attach_picker(page)
        page.run_task(self._pick_archive)

    async def _pick_archive(self) -> None:
        files = await self._picker.pick_files(
            dialog_title="Selecione o pacote do plugin",
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=ARCHIVE_EXTENSIONS,
            allow_multiple=False,
        )
        path = next((Path(item.path) for item in files if item.path), None)
        if path is None:
            return
        self._set_busy(True, "Conferindo o pacote...")
        try:
            info = await asyncio.to_thread(self.prepare, path)
        except PluginError as error:
            self._fail("Pacote recusado", f"{error.code}: {error}")
            return
        except OSError as error:
            self._fail("Pacote recusado", str(error))
            return
        finally:
            self._set_busy(False, "")
        # Conferido: cancelar o diálogo não deixa o aviso de andamento na tela.
        self._ok("")
        self._confirm(path, info)

    def _confirm(self, archive: Path, info: PackageInfo) -> None:
        page = self._page()
        if page is None:
            return
        # Antes da releitura: ela descarta a página de um plugin que quebrou no
        # disco, e a execução em curso ainda grava em ``data/``.
        running = next(
            (item for item in self._scan.valid if item.id == info.manifest.id),
            None,
        )
        if running is not None and self._refuse_in_use(running):
            return
        # A pasta pode ter sido mexida por fora: decide pelo disco de agora.
        self.read()
        if self._offer_replace(archive, info):
            return
        installed = next(
            (item for item in self._scan.valid if item.id == info.manifest.id),
            None,
        )
        if installed is not None and self._refuse_in_use(installed):
            return

        def confirm() -> None:
            # Marca ocupado já no clique: o segundo clique não dispara outra.
            if self._busy:
                return
            if installed is not None and self._refuse_in_use(installed):
                page.pop_dialog()
                return
            self._set_busy(True, "Instalando...")
            if installed is not None:
                self._start_swap(installed.id)
            page.pop_dialog()
            page.run_task(self._install_async, archive, installed is not None, info)

        if installed is None:
            dialog = plugin_cards.install_dialog(
                info, on_confirm=confirm, on_cancel=page.pop_dialog
            )
        else:
            dialog = plugin_cards.update_dialog(
                installed,
                info,
                width=_dialog_width(page),
                on_confirm=confirm,
                on_cancel=page.pop_dialog,
            )
        page.show_dialog(dialog)

    def _offer_replace(self, archive: Path, info: PackageInfo) -> bool:
        """Instalado com erro: pergunta se o pacote entra no lugar.

        ``False`` se não há pasta com erro para este ``id``.
        """
        plugin_id = info.manifest.id
        broken = next(
            (item for item in self._scan.invalid if item.path.name == plugin_id),
            None,
        )
        page = self._page()
        if broken is None or page is None:
            return False
        if not _removable(broken.path):
            page.show_dialog(
                plugin_cards.blocked_dialog(plugin_id, on_close=page.pop_dialog)
            )
            return True
        data = has_data(broken.path)

        def confirm() -> None:
            if self._busy:
                return
            self._set_busy(True, "Instalando...")
            page.pop_dialog()
            done = (
                f"{info.manifest.name} {info.manifest.version} instalado "
                "no lugar da versão com erro."
            )
            if data:
                done += " Os dados foram mantidos."
            page.run_task(self._install_async, archive, True, info, done)

        page.show_dialog(
            plugin_cards.replace_dialog(
                broken,
                info,
                installed_version=recorded_version(broken.path),
                has_data=data,
                width=_dialog_width(page),
                on_confirm=confirm,
                on_cancel=page.pop_dialog,
            )
        )
        return True

    def _refuse_in_use(self, plugin: InstalledPlugin) -> bool:
        """Trocar o plugin descarta a página: não com ela ocupada."""
        if not tool_busy(self._tool_pages.get(plugin.id)):
            return False
        self._fail_text(f"{plugin.name} está em uso. Espere terminar e tente de novo.")
        return True

    def _start_swap(self, plugin_id: str) -> None:
        """Trava a página montada: a versão antiga não executa durante a troca."""
        self._swapping = plugin_id
        self._lock_view(plugin_id, True)

    def _end_swap(self) -> None:
        if self._swapping is not None:
            self._lock_view(self._swapping, False)
            self._swapping = None

    def _lock_view(self, plugin_id: str, locked: bool) -> None:
        view = self._tool_pages.get(plugin_id)
        if view is None:
            return
        view.disabled = locked
        with contextlib.suppress(RuntimeError):
            view.update()

    async def _install_async(
        self,
        archive: Path,
        replace: bool = False,
        info: PackageInfo | None = None,
        done: str = "",
    ) -> None:
        self._set_busy(True, "Instalando...")
        duplicate: str | None = None
        try:
            plugin = await asyncio.to_thread(
                self._install_files, archive, replace=replace
            )
        except PluginError as error:
            if error.code != "plugin_duplicate":
                self._fail("Não foi possível instalar", f"{error.code}: {error}")
                return
            duplicate = str(error)
        except OSError as error:
            self._fail("Não foi possível instalar", str(error))
            return
        finally:
            self._end_swap()
            self._set_busy(False, "")
        if duplicate is not None:
            self._after_duplicate(archive, info, duplicate)
            return
        self._after_change(plugin.id)
        self._ok(done or f"{plugin.name} {plugin.version} instalado.")

    def _after_duplicate(
        self, archive: Path, info: PackageInfo | None, message: str
    ) -> None:
        """Pasta que apareceu ou quebrou depois do diálogo de instalar."""
        self._ok("")
        self.read()
        if info is None or not self._offer_replace(archive, info):
            self._fail("Não foi possível instalar", message)

    # --- UI: salvar os dados ----------------------------------------------

    def _save_plugin_clicked(self, plugin: InstalledPlugin) -> None:
        if self._busy or self._refuse_in_use(plugin):
            return
        self._start_save(plugin.path, plugin.name, plugin.version, plugin.id)

    def _save_broken_clicked(self, path: Path) -> None:
        if not self._busy:
            self._start_save(path, path.name, "", None)

    def _start_save(
        self, path: Path, name: str, version: str, plugin_id: str | None
    ) -> None:
        page = self._page()
        if page is None:
            return
        self._notice.value = ""
        self._saves[path] = ("running", "Salvando os dados…")
        self._set_busy(True, "")
        # O plugin não pode rodar e gravar no meio da cópia.
        if plugin_id is not None:
            self._start_swap(plugin_id)
        self._render_list()
        page.run_task(self._save_data_async, path, name, version)

    async def _save_data_async(self, path: Path, name: str, version: str) -> None:
        try:
            target = await asyncio.to_thread(
                save_data,
                path,
                name=name,
                version=version,
                root=self._backups_root,
            )
        except (PluginError, OSError) as error:
            self._saves[path] = (
                "error",
                "Não foi possível salvar os dados: "
                f"{str(error).rstrip('.')}. Nada foi alterado.",
            )
        else:
            self._saves[path] = (
                "ok",
                f"Cópia dos dados de “{name}” salva em {target}",
            )
        finally:
            self._end_swap()
            self._set_busy(False, "")
            self._render_list()

    # --- UI: remover ------------------------------------------------------

    def _remove_clicked(self, plugin_id: str, name: str) -> None:
        page = self._page()
        if page is None or self._busy:
            return

        def confirm() -> None:
            if self._busy:
                return
            self._set_busy(True, "Removendo...")
            page.pop_dialog()
            page.run_task(self._remove_async, plugin_id, name)

        page.show_dialog(
            plugin_cards.remove_dialog(
                name, on_confirm=confirm, on_cancel=page.pop_dialog
            )
        )

    async def _remove_async(self, plugin_id: str, name: str) -> None:
        self._set_busy(True, "Removendo...")
        try:
            await asyncio.to_thread(uninstall_plugin, plugin_id, root=self._root)
        except PluginError as error:
            self.read()
            self._fail("Não foi possível remover", f"{error.code}: {error}")
            return
        except OSError as error:
            self._fail("Não foi possível remover", str(error))
            return
        finally:
            self._set_busy(False, "")
        self._after_change(plugin_id)
        self._ok(f"{name} removido.")

    # --- utilidades -------------------------------------------------------

    def _page(self) -> ft.Page | None:
        try:
            page = self.control.page
        except RuntimeError:
            return None
        if page is None or not hasattr(page, "run_task"):
            return None
        return page

    def _attach_picker(self, page: ft.Page) -> None:
        if not self._picker_attached:
            page.services.append(self._picker)
            self._picker_attached = True

    def _open_guide(self) -> None:
        if not self._open_url(PLUGIN_GUIDE_URL):
            self._fail_text(
                "Não foi possível abrir o navegador. O guia está em "
                f"{PLUGIN_GUIDE_URL.removeprefix('https://')}"
            )

    def _open_folder(self, path: Path) -> None:
        try:
            open_folder(path)
        except OSError as error:
            self._fail("Não foi possível abrir a pasta", str(error))

    def _set_busy(self, busy: bool, message: str) -> None:
        """Uma ação por vez na pasta de plugins: instalar e a lista travam."""
        self._busy = busy
        self._install_button.disabled = busy
        self._list.disabled = busy
        if message:
            self._notice.value = message
            self._notice.color = theme.palette.SECONDARY_TEXT
            self._reveal_notice()
        self._refresh()

    def _ok(self, message: str) -> None:
        self._notice.value = message
        self._notice.color = theme.palette.GREEN
        self._refresh()

    def _fail(self, title: str, detail: str) -> None:
        self._fail_text(f"{title}: {detail}")

    def _fail_text(self, message: str) -> None:
        self._notice.value = message
        self._notice.color = theme.palette.RED
        self._refresh()
        self._reveal_notice()

    def _follow_scroll(self, event: ft.OnScrollEvent) -> None:
        self._scrolled = event.pixels
        if self._on_scroll is not None:
            self._on_scroll(event)

    def _reveal_notice(self) -> None:
        """O aviso fica no topo da coluna que rola: volta até ele (S69)."""
        page = self._page()
        if page is None or self._scrolled <= 0:
            return
        column = cast(ft.Column, cast(ft.Container, self.control).content)
        page.run_task(column.scroll_to, 0)

    def _refresh(self) -> None:
        with contextlib.suppress(RuntimeError):
            self.control.update()


def _dialog_width(page: ft.Page) -> int:
    """Largura do diálogo que cabe na janela."""
    available = (getattr(page, "width", None) or 600) - DIALOG_MARGIN
    return int(max(DIALOG_MIN_WIDTH, min(DIALOG_WIDTH, available)))


def _removable(path: Path) -> bool:
    """O app só apaga pasta real cujo nome é um id de plugin."""
    try:
        validate_id(path.name, source="plugin")
    except PluginError:
        return False
    return not (path.is_symlink() or is_junction(path))


def build(drive: DriveSession | None = None) -> ft.Control:
    """Fábrica da página usada pelo registro de ferramentas."""
    return PluginsPage(drive=drive).control


__all__ = ["PluginsPage", "build"]
