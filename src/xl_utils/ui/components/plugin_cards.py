"""Cartões e diálogos da área Plugins: construtores puros, sem estado.

Nada aqui chama ``update()`` nem guarda a página: quem monta (``PluginsPage``)
passa os callbacks e decide quando atualizar o Flet.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import flet as ft

from xl_utils.core.plugins.api_version import compare_versions
from xl_utils.core.plugins.package import PackageInfo
from xl_utils.core.plugins.page import describe_permissions
from xl_utils.shared.plugins.install import InstalledPlugin, InvalidPlugin
from xl_utils.ui import responsive, theme
from xl_utils.ui.icons import plugin_icon


def card(
    content: ft.Control,
    *,
    border: str,
    padding: ft.Padding | int = 16,
) -> ft.Container:
    """Caixa de cartão da lista."""
    return ft.Container(
        content=content,
        bgcolor=theme.palette.SURFACE,
        border=ft.Border.all(1, border),
        border_radius=12,
        padding=padding,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
    )


# Abaixo desta largura de janela o cabeçalho e os cartões de Plugins se rearrumam.
PLUGINS_BREAKPOINT = 801


def empty_list() -> ft.Control:
    """Texto da lista sem nenhum plugin."""
    return ft.Text(
        "Nenhum plugin instalado ainda. Use “Instalar plugin” "
        "com um pacote .tar.xz e o sidecar .sha256.",
        size=theme.FONT_SM,
        color=theme.palette.SECONDARY_TEXT,
    )


def _stack(row: ft.Row) -> ft.Row:
    return responsive.register(row, PLUGINS_BREAKPOINT, _stack_card_header)


def _stack_card_header(row: ft.Row, narrow: bool) -> None:
    """Na janela estreita o ícone some e os botões descem para baixo do nome."""
    icon, text = row.controls[:2]
    assert isinstance(icon, ft.Icon) and isinstance(text, ft.Column)
    row.wrap = narrow
    icon.visible = not narrow
    text.expand = None if narrow else True
    text.width = responsive.FULL_WIDTH if narrow else None


def guide_card(version: str, *, on_open: Callable[[], None]) -> ft.Control:
    """Versão da API e botão do guia do autor, num cartão só."""
    return card(
        ft.Row(
            controls=[
                ft.Text(
                    f"API de plugins {version}",
                    size=theme.FONT_SM,
                    color=theme.palette.SUBTLE_TEXT,
                ),
                ft.FilledTonalButton(
                    "Como criar um plugin",
                    icon=ft.Icons.OPEN_IN_NEW,
                    bgcolor=theme.palette.SELECTED_BG,
                    on_click=lambda _event: on_open(),
                ),
            ],
            spacing=12,
            run_spacing=8,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        border=theme.palette.BORDER,
        padding=ft.Padding.symmetric(vertical=8, horizontal=12),
    )


def save_button(has_data: bool, *, on_save: Callable[[], None]) -> ft.IconButton:
    """Disquete do cartão; apagado quando o plugin não tem dados."""
    return ft.IconButton(
        icon=ft.Icons.SAVE_OUTLINED,
        icon_size=18,
        tooltip="Salvar cópia dos dados" if has_data else "Este plugin não tem dados",
        disabled=not has_data,
        on_click=lambda _event: on_save(),
    )


def _status_text(status: tuple[str, str]) -> ft.Control:
    """Resultado de salvar, dentro do cartão: ``(tipo, mensagem)``."""
    kind, message = status
    color = {
        "ok": theme.palette.GREEN,
        "error": theme.palette.ERROR_TEXT,
        "running": theme.palette.SECONDARY_TEXT,
    }[kind]
    return ft.Text(message, size=theme.FONT_SM, color=color, selectable=True)


def plugin_card(
    plugin: InstalledPlugin,
    *,
    has_data: bool,
    status: tuple[str, str] | None,
    on_save: Callable[[InstalledPlugin], None],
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
                _stack(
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
                                        color=theme.palette.SECONDARY_TEXT,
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
                            save_button(has_data, on_save=lambda: on_save(plugin)),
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
                    )
                ),
                ft.Text(
                    description, size=theme.FONT_SM, color=theme.palette.SUBTLE_TEXT
                ),
                ft.Text(permissions, size=theme.FONT_XS, color=theme.palette.ORANGE),
                ft.Text(
                    str(plugin.path),
                    size=theme.FONT_XS,
                    color=theme.palette.SECONDARY_TEXT,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    tooltip=str(plugin.path),
                ),
                *([_status_text(status)] if status else []),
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
    has_data: bool,
    status: tuple[str, str] | None,
    on_folder: Callable[[Path], None],
    on_save: Callable[[Path], None],
    on_remove: Callable[[Path], None] | None,
) -> ft.Control:
    """Cartão de uma pasta inválida: erro, salvar dados, pasta e remover.

    Sem ``on_remove`` (pasta que o app não sabe apagar), a remoção é manual.
    """
    if on_remove is None:
        hint = (
            "Corrija ou remova esta pasta manualmente; ela não aparece como ferramenta."
        )
    else:
        hint = "Para trocar, use “Instalar plugin” com o pacote novo."
        if has_data:
            hint += " Salve os dados antes de remover."
    remove: list[ft.Control] = []
    if on_remove is not None:
        remove.append(
            ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                icon_size=18,
                tooltip="Remover plugin",
                on_click=lambda _event: on_remove(path),
            )
        )
    return card(
        ft.Column(
            controls=[
                _stack(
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
                                        color=theme.palette.ERROR_TEXT,
                                    ),
                                ],
                                spacing=1,
                                expand=True,
                            ),
                            save_button(has_data, on_save=lambda: on_save(path)),
                            ft.OutlinedButton(
                                "Pasta",
                                icon=ft.Icons.FOLDER_OPEN,
                                on_click=lambda _event: on_folder(path),
                            ),
                            *remove,
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                ),
                *(
                    [
                        ft.Text(
                            hint, size=theme.FONT_XS, color=theme.palette.SECONDARY_TEXT
                        )
                    ]
                    if hint
                    else []
                ),
                *([_status_text(status)] if status else []),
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
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Instalar plugin?"),
        content=ft.Column(
            controls=[*_package_summary(info), _trust_warning()],
            spacing=8,
            tight=True,
        ),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _event: on_cancel()),
            ft.FilledButton("Instalar", on_click=lambda _event: on_confirm()),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )


def replace_dialog(
    broken: InvalidPlugin,
    info: PackageInfo,
    *,
    installed_version: str | None,
    has_data: bool,
    width: int,
    on_confirm: Callable[[], None],
    on_cancel: Callable[[], object],
) -> ft.AlertDialog:
    """Troca de um plugin com erro: mostra o motivo e o pacote que entra."""
    new = info.manifest
    version = f" (versão {installed_version})" if installed_version else ""
    body: list[ft.Control] = [
        ft.Text(f"O plugin instalado{version} não abre:", size=theme.FONT_SM),
        _alert_row(ft.Icons.ERROR_OUTLINE, f"{broken.code} · {broken.message}"),
    ]
    if (
        installed_version
        and compare_versions(installed_version, new.version) == "older"
    ):
        body.append(
            _alert_row(
                ft.Icons.WARNING_AMBER,
                f"A versão {new.version} é mais antiga que a instalada "
                f"({installed_version}). Ela pode não entender os dados "
                "gravados pela mais nova.",
            )
        )
    body.extend(_package_summary(info))
    if has_data:
        body.append(_data_kept())
    body.append(_trust_warning())
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Substituir o plugin com erro?"),
        # Rola o diálogo todo: ``scroll`` na coluna esticaria a caixa até o fim.
        scrollable=True,
        content=ft.Container(
            content=ft.Column(controls=body, spacing=8, tight=True),
            width=width,
        ),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _event: on_cancel()),
            ft.FilledButton("Substituir", on_click=lambda _event: on_confirm()),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )


def _package_summary(info: PackageInfo) -> list[ft.Control]:
    """Nome, API, descrição e permissões do pacote que vai entrar."""
    manifest = info.manifest
    permissions = ", ".join(describe_permissions(manifest.permissions))
    return [
        ft.Text(f"{manifest.name} {manifest.version}", weight=ft.FontWeight.BOLD),
        ft.Text(
            f"{manifest.id} · API {manifest.api_label}",
            size=theme.FONT_XS,
            color=theme.palette.SECONDARY_TEXT,
        ),
        ft.Text(manifest.description, size=theme.FONT_SM),
        ft.Text(
            f"Permissões declaradas: {permissions}.",
            size=theme.FONT_SM,
            color=theme.palette.ORANGE,
        ),
    ]


def _trust_warning() -> ft.Control:
    return ft.Text(
        "O plugin roda no mesmo processo, com os direitos "
        "do seu usuário. Instale só o que você confia.",
        size=theme.FONT_XS,
        color=theme.palette.SECONDARY_TEXT,
    )


def _data_kept() -> ft.Control:
    return ft.Text(
        "Os dados que o plugin guardou (data/) são mantidos.", size=theme.FONT_SM
    )


def _alert_row(icon: ft.IconData, text: str) -> ft.Control:
    """Ícone vermelho e texto na cor comum, que tem contraste no diálogo."""
    return ft.Row(
        controls=[
            ft.Icon(icon, color=theme.palette.RED, size=18),
            ft.Text(text, size=theme.FONT_SM, expand=True),
        ],
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )


def update_dialog(
    installed: InstalledPlugin,
    info: PackageInfo,
    *,
    width: int,
    on_confirm: Callable[[], None],
    on_cancel: Callable[[], object],
) -> ft.AlertDialog:
    """Compara o plugin instalado com o pacote antes de trocar o código."""
    old = installed.manifest
    new = info.manifest
    change = compare_versions(installed.version, new.version)
    title, verb = {
        "newer": (f"Atualizar {installed.name}?", "Atualizar"),
        "same": (f"Reinstalar {installed.name}?", "Reinstalar"),
        "older": (
            f"Voltar a versão de {installed.name}?",
            f"Voltar para a {new.version}",
        ),
    }[change]
    body: list[ft.Control] = []
    if change == "same":
        body.append(
            ft.Text(
                f"A versão {new.version} já está instalada. "
                "O código será copiado de novo.",
                size=theme.FONT_SM,
            )
        )
    elif change == "older":
        body.append(
            ft.Text(
                f"⚠ A versão {new.version} é mais antiga que a instalada "
                f"({installed.version}). Ela pode não entender os dados "
                "gravados pela mais nova.",
                size=theme.FONT_SM,
                color=theme.palette.RED,
            )
        )
    body.extend(
        [
            _compare_row("", "Instalada", "Do pacote", bold=True),
            _compare_row("Versão", installed.version, new.version),
            _compare_row(
                "Autor",
                _authors(old.authors if old else ()),
                _authors(new.authors),
            ),
            _compare_row("API", installed.api_label, new.api_label),
            _compare_row(
                "Acesso",
                ", ".join(describe_permissions(old.permissions))
                if old
                else "manifesto indisponível",
                ", ".join(describe_permissions(new.permissions)),
            ),
            _data_kept(),
        ]
    )
    return ft.AlertDialog(
        modal=True,
        title=ft.Text(title),
        # Rola o diálogo todo: ``scroll`` na coluna esticaria a caixa até o fim.
        scrollable=True,
        content=ft.Container(
            content=ft.Column(controls=body, spacing=8, tight=True),
            width=width,
        ),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _event: on_cancel()),
            ft.FilledButton(verb, on_click=lambda _event: on_confirm()),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )


def _authors(authors: tuple[str, ...]) -> str:
    return ", ".join(authors) or "—"


def _compare_row(label: str, old: str, new: str, *, bold: bool = False) -> ft.Control:
    """Linha da comparação: textos que quebram, o que ``DataTable`` não faz."""
    weight = ft.FontWeight.BOLD if bold else None
    return ft.Row(
        controls=[
            ft.Text(label, size=theme.FONT_SM, weight=ft.FontWeight.BOLD, width=64),
            ft.Text(old, size=theme.FONT_SM, weight=weight, expand=True),
            ft.Text(new, size=theme.FONT_SM, weight=weight, expand=True),
        ],
        spacing=10,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )


def blocked_dialog(
    plugin_id: str,
    *,
    on_close: Callable[[], object],
) -> ft.AlertDialog:
    """Pasta com erro que é link ou junction: o app não troca; nada muda."""
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Não dá para atualizar"),
        content=ft.Text(
            f"O plugin “{plugin_id}” já está instalado, mas está com erro."
        ),
        actions=[ft.TextButton("Fechar", on_click=lambda _event: on_close())],
        actions_alignment=ft.MainAxisAlignment.END,
    )


def remove_dialog(
    name: str,
    *,
    on_confirm: Callable[[], None],
    on_cancel: Callable[[], object],
) -> ft.AlertDialog:
    """Confirmação de remoção do plugin e da pasta ``data/`` dele."""
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Remover plugin?"),
        content=ft.Text(
            f"{name} será removido, junto com a pasta data/ "
            "dele. Essa ação não pode ser desfeita.",
        ),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _event: on_cancel()),
            ft.FilledButton("Remover", on_click=lambda _event: on_confirm()),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
