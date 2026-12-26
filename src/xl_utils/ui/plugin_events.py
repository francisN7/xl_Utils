"""Contém exceções dos manipuladores de evento dos controles de plugin.

Sem isto o Flet grava o traceback no log e troca o app inteiro por uma tela de
erro com a mensagem, que pode ter conteúdo de célula. Só o tipo do erro sai daqui.

O dono do controle é a marca mais próxima, subindo pelos pais (``mark``). Sem
marca (diálogo aberto pelo plugin), vale o módulo do manipulador e o que a
página registrou para o pacote (``register``). Falha do próprio app sobe como
antes.
"""

import contextlib
import functools
import logging
from collections.abc import Callable

import flet as ft
from flet.controls.base_control import BaseControl

from xl_utils.shared.plugins.loader import MODULE_PREFIX

Callback = Callable[[str], None]

_MARK = "_xl_plugin_owner"
_REGISTRY = "_xl_plugin_failures"
_INSTALLED = "_xl_plugin_guard"
# O Flet embrulha o ``on_dismiss`` do diálogo aberto e guarda o original aqui.
_DISMISS_ORIGINAL = "_managed_dialog_dismiss_original"

_logger = logging.getLogger(__name__)


def mark(control: object, callback: Callback | None) -> None:
    """Diz de quem é o controle e tudo abaixo dele; ``None`` é do app."""
    setattr(control, _MARK, (callback,))


def register(page: object, package: str, callback: Callback) -> Callable[[], None]:
    """Quem avisar quando falhar um controle solto do pacote, nesta página.

    Vale o registro mais recente; a função devolvida o desfaz.
    """
    registry: dict[str, list[Callback]] | None = getattr(page, _REGISTRY, None)
    if registry is None:
        registry = {}
        setattr(page, _REGISTRY, registry)
    stack = registry.setdefault(package, [])
    stack.append(callback)

    def unregister() -> None:
        if callback in stack:
            stack.remove(callback)

    return unregister


def install() -> None:
    """Embrulha o disparo de eventos do Flet; chamar de novo não faz nada."""
    original = BaseControl._trigger_event
    if getattr(original, _INSTALLED, False):
        return

    @functools.wraps(original)
    async def guarded(
        self: BaseControl,
        event_name: str,
        event_data: object,
        e: ft.ControlEvent | None = None,
    ) -> None:
        # Antes de chamar: o manipulador pode tirar o controle da árvore.
        owner = _owner(self, event_name)
        kind = ""
        try:
            await original(self, event_name, event_data, e)
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            if owner is None:
                raise
            kind = type(error).__name__
        # Fora do ``except``: uma falha no aviso não carrega a exceção do plugin.
        if owner is not None and kind:
            _report(kind, *owner)

    setattr(guarded, _INSTALLED, True)
    BaseControl._trigger_event = guarded  # pyright: ignore[reportAttributeAccessIssue]


_Owner = tuple[Callback | None, ft.DialogControl | None, ft.Page | None]


def _owner(control: BaseControl, event_name: str) -> _Owner | None:
    """``(aviso, diálogo, página)`` se o controle é de plugin; senão ``None``."""
    dialog: ft.DialogControl | None = None
    page: ft.Page | None = None
    marked: tuple[Callback | None] | None = None
    node: BaseControl | None = control
    while node is not None:
        if dialog is None and isinstance(node, ft.DialogControl):
            dialog = node
        if marked is None:
            marked = getattr(node, _MARK, None)
        if isinstance(node, ft.Page):
            page = node
        node = node.parent
    if marked is not None:
        callback = marked[0]
        return None if callback is None else (callback, dialog, page)
    package = _plugin_package(control, event_name)
    if not package:
        return None
    stack = getattr(page, _REGISTRY, {}).get(package)
    return (stack[-1] if stack else None), dialog, page


def _plugin_package(control: BaseControl, event_name: str) -> str:
    """Pacote do plugin que escreveu o manipulador, ou vazio."""
    handler = getattr(control, f"on_{event_name}", None)
    if event_name == "dismiss" and isinstance(control, ft.DialogControl):
        handler = getattr(control, _DISMISS_ORIGINAL, None) or handler
    while isinstance(handler, functools.partial):
        handler = handler.func
    if handler is None:
        return ""
    module = getattr(handler, "__module__", None) or type(handler).__module__
    return module.split(".")[0] if module.startswith(MODULE_PREFIX) else ""


def _report(
    kind: str,
    callback: Callback | None,
    dialog: ft.DialogControl | None,
    page: ft.Page | None,
) -> None:
    _logger.warning("Falha em controle de plugin (%s).", kind)
    if dialog is not None:
        _close(dialog, page)
    if callback is None:
        return
    failure = ""
    try:
        callback(kind)
    except Exception as error:  # o aviso falhou: não derrubar a sessão
        failure = type(error).__name__
    if failure:
        _logger.warning("Não deu para avisar a falha do plugin (%s).", failure)


def _close(dialog: ft.DialogControl, page: ft.Page | None) -> None:
    """Fecha o diálogo do plugin; se ele não se envia mais, tira da pilha."""
    try:
        dialog.open = False
        dialog.update()
    except Exception:  # valor inválido posto pelo plugin
        with contextlib.suppress(Exception):
            assert page is not None
            page._dialogs.controls.remove(dialog)
            page._dialogs.update()


__all__ = ["install", "mark", "register"]
