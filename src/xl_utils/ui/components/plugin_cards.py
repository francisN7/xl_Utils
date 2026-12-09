"""Cartões e diálogos da área Plugins: construtores puros, sem estado.

Nada aqui chama ``update()`` nem guarda a página: quem monta (``PluginsPage``)
passa os callbacks e decide quando atualizar o Flet.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import flet as ft

from xl_utils.core.plugins.package import PackageInfo
from xl_utils.core.plugins.page import describe_permissions
from xl_utils.shared.plugins.install import InstalledPlugin
from xl_utils.ui import theme
from xl_utils.ui.icons import plugin_icon


def card(content: ft.Control, *, border: str) -> ft.Container:
    """Caixa de cartão da lista."""
    return ft.Container(
        content=content,
        bgcolor=theme.palette.SURFACE,
        border=ft.Border.all(1, border),
        border_radius=12,
        padding=16,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
    )


def empty_list() -> ft.Control:
    """Texto da lista sem nenhum plugin."""
    return ft.Text(
        "Nenhum plugin instalado ainda. Use “Instalar plugin” "
        "com um pacote .tar.xz e o sidecar .sha256.",
        size=theme.FONT_SM,
        color=theme.palette.MUTED,
    )


def plugin_card(
    plugin: InstalledPlugin,
    *,
    on_open: Callable[[InstalledPlugin], None],
    on_folder: Callable[[Path], None],
    on_remove: Callable[[InstalledPlugin], None],
) -> ft.Control:
    """Cartão de um plugin válido, com Abrir, Pasta e Remover."""
    manifest = plugin.manifest
    permissions = (
        ", ".join(describe_permissions(manifest.permissions))
        if manifest
        else "manifesto indisponível"
    )
    description = manifest.description if manifest else ""
    api = f"API {plugin.api_label}"
    return card(
        ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(
                            plugin_icon(manifest.ui.icon if manifest else ""),
                            color=theme.palette.PURPLE,
                            size=20,
                        ),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    plugin.name,
                                    size=theme.FONT_MD,
                                    weight=ft.FontWeight.BOLD,
                                ),
                                ft.Text(
                                    f"{plugin.id} · v{plugin.version} · {api}",
                                    size=theme.FONT_XS,
                                    color=theme.palette.MUTED,
                                ),
                            ],
                            spacing=1,
                            expand=True,
                        ),
                        ft.FilledButton(
                            "Abrir",
                            icon=ft.Icons.PLAY_ARROW,
                            on_click=lambda _event: on_open(plugin),
                        ),
                        ft.OutlinedButton(
                            "Pasta",
                            icon=ft.Icons.FOLDER_OPEN,
                            on_click=lambda _event: on_folder(plugin.path),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_size=18,
                            tooltip="Remover plugin",
                            on_click=lambda _event: on_remove(plugin),
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(
                    description, size=theme.FONT_SM, color=theme.palette.SUBTLE_TEXT
                ),
                ft.Text(permissions, size=theme.FONT_XS, color=theme.palette.ORANGE),
                ft.Text(
                    str(plugin.path),
                    size=theme.FONT_XS,
                    color=theme.palette.MUTED,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    tooltip=str(plugin.path),
                ),
            ],
            spacing=8,
        ),
        border=theme.palette.BORDER,
    )


def invalid_card(
    path: Path,
    code: str,
    message: str,
    *,
    on_folder: Callable[[Path], None],
) -> ft.Control:
    """Cartão de uma pasta inválida: só mostra o erro e abre a pasta."""
    return card(
        ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.ERROR_OUTLINE, color=theme.palette.RED, size=20
                        ),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    path.name,
                                    size=theme.FONT_MD,
                                    weight=ft.FontWeight.BOLD,
                                ),
                                ft.Text(
                                    f"{code} · {message}",
                                    size=theme.FONT_XS,
                                    color=theme.palette.RED,
                                ),
                            ],
                            spacing=1,
                            expand=True,
                        ),
                        ft.OutlinedButton(
                            "Pasta",
                            icon=ft.Icons.FOLDER_OPEN,
                            on_click=lambda _event: on_folder(path),
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(
                    "Corrija ou remova esta pasta manualmente; ela não "
                    "aparece como ferramenta.",
                    size=theme.FONT_XS,
                    color=theme.palette.MUTED,
                ),
            ],
            spacing=8,
        ),
        border=theme.palette.ERROR_BG,
    )


def install_dialog(
    info: PackageInfo,
    *,
    on_confirm: Callable[[], None],
    on_cancel: Callable[[], object],
) -> ft.AlertDialog:
    """Confirmação de instalação com nome, API e permissões declaradas."""
    manifest = info.manifest
    permissions = ", ".join(describe_permissions(manifest.permissions))
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Instalar plugin?"),
        content=ft.Column(
            controls=[
                ft.Text(
                    f"{manifest.name} {manifest.version}",
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text(
                    f"{manifest.id} · API {manifest.api_label}",
                    size=theme.FONT_XS,
                    color=theme.palette.MUTED,
                ),
                ft.Text(manifest.description, size=theme.FONT_SM),
                ft.Text(
                    f"Permissões declaradas: {permissions}.",
                    size=theme.FONT_SM,
                    color=theme.palette.ORANGE,
                ),
                ft.Text(
                    "O plugin roda no mesmo processo, com os direitos "
                    "do seu usuário. Instale só o que você confia.",
                    size=theme.FONT_XS,
                    color=theme.palette.MUTED,
                ),
            ],
            spacing=8,
            tight=True,
        ),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _event: on_cancel()),
            ft.FilledButton("Instalar", on_click=lambda _event: on_confirm()),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )


def remove_dialog(
    plugin: InstalledPlugin,
    *,
    on_confirm: Callable[[], None],
    on_cancel: Callable[[], object],
) -> ft.AlertDialog:
    """Confirmação de remoção do plugin e da pasta ``data/`` dele."""
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Remover plugin?"),
        content=ft.Text(
            f"{plugin.name} será removido, junto com a pasta data/ "
            "dele. Essa ação não pode ser desfeita.",
        ),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _event: on_cancel()),
            ft.FilledButton("Remover", on_click=lambda _event: on_confirm()),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
