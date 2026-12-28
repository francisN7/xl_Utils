"""Corpo da página desenhado pelo plugin: monta, lê e isola os erros (ADR 0044).

Controle do plugin que falha com execução ou resultado na tela deixa os anexos
e o painel no lugar: o aviso substitui só a parte do plugin.

Mensagem de exceção do plugin pode ter conteúdo de célula: tela, log e
diagnóstico recebem só o tipo. A exceção é o ``ValueError`` de ``read``, que o
contrato mostra ao usuário.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import cast

import flet as ft

from xl_utils.core.errors import InputError
from xl_utils.core.plugins.custom_page import PageView
from xl_utils.shared.log import RunLog, build_diagnostics
from xl_utils.shared.plugins.install import InstalledPlugin
from xl_utils.shared.plugins.loader import (
    PluginLoader,
    PluginLoadError,
    package_name,
)
from xl_utils.ui import plugin_events, theme
from xl_utils.ui.components.plugin_free_area import HostContext
from xl_utils.ui.components.result_log import COPY_FAILED
from xl_utils.ui.components.tool_cards import card, split
from xl_utils.ui.components.tool_layout import PAGE_PADDING, ToolLayout
from xl_utils.ui.components.tool_run import RunFailure

# Janela inicial do app: vale enquanto a página não informa a largura.
DEFAULT_WINDOW_WIDTH = 1200.0
ERROR_WIDTH = 460
EMPTY_READ = "Confira o que foi preenchido."


class PageContractError(Exception):
    """``page`` não cumpriu o contrato; a mensagem é do host."""


class PageContext(HostContext):
    """``ctx`` de ``page``: o que o plugin lê do host, sempre na hora."""

    def __init__(self, host: PluginPage) -> None:
        super().__init__(host.width)
        self._host = host
        self.used: set[str] = set()

    @property
    def inputs(self) -> Mapping[str, Path]:
        return self._host.inputs()

    @property
    def files(self) -> tuple[Path, ...]:
        return tuple(self._host.layout.state.files)

    @property
    def attachments(self) -> ft.Control:
        self.used.add("attachments")
        return self._host.layout.attachments

    @property
    def result(self) -> ft.Control:
        self.used.add("result")
        return self._host.layout.result.control

    def card(self, title: str, control: ft.Control) -> ft.Control:
        return card(title, control)

    def split(
        self,
        left: ft.Control | list[ft.Control],
        right: ft.Control | list[ft.Control],
    ) -> ft.Control:
        return split(left, right)


class PluginPage:
    """O corpo de uma página de plugin; o resto da tela é do ``ToolLayout``."""

    layout: ToolLayout

    def __init__(self, plugin: InstalledPlugin, loader: PluginLoader) -> None:
        self._plugin = plugin
        self._loader = loader
        # Nasce vazio: o código só é importado quando a página fica à vista.
        self.body = ft.Container(expand=True)
        self._view: PageView | None = None
        self._mounted = False
        self._page: ft.Page | None = None
        self._unregister: Callable[[], None] | None = None

    def dispose(self) -> None:
        """Página descartada: solta o registro que a prenderia na sessão."""
        if self._unregister is not None:
            self._unregister()
            self._unregister = None

    def bind(self, layout: ToolLayout) -> None:
        self.layout = layout
        plugin_events.mark(self.body, self._control_failed)
        # Ficam dentro do corpo, mas são do app.
        plugin_events.mark(layout.attachments, None)
        plugin_events.mark(layout.result.control, None)

    def width(self) -> float:
        total = getattr(self._page, "width", None) or DEFAULT_WINDOW_WIDTH
        return max(0.0, theme.space_beside_sidebar(total) - 2 * PAGE_PADDING)

    def inputs(self) -> dict[str, Path]:
        """Chave do manifesto → arquivo, só dos slots preenchidos."""
        manifest = self._plugin.manifest
        slots = () if manifest is None else manifest.ui.inputs
        chosen = self.layout.state.inputs
        return {
            slot.key: path
            for slot in slots
            if (path := chosen.get(slot.label)) is not None
        }

    def show(self) -> None:
        """Monta uma vez, com a página à vista: o Flet só valida no ``update``."""
        self._page = self.layout._page() or self._page
        if self._mounted:
            return
        self._mounted = True
        if self._page is not None:  # diálogo aberto pelo plugin
            self._unregister = plugin_events.register(
                self._page, package_name(self._plugin.id), self._control_failed
            )
        try:
            function = self._loader.page(self._plugin)
            context = PageContext(self)
            view = _checked(function(context), context.used)
            self.body.content = cast(ft.Control, view.control)  # ver _checked
            self._send()
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            self._fail(error)
            return
        self._view = view

    def changed(self) -> None:
        """Anexo ou aba mudou: o plugin atualiza os próprios controles."""
        view = self._view
        if view is None or view.changed is None:
            return
        try:
            view.changed()
            self._send()
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            self._fail(error)

    def read(self) -> dict[str, object]:
        """As opções da execução; ``InputError`` ou ``RunFailure`` a recusam."""
        view = self._view
        if view is None:
            raise self._read_failure("PageContractError")
        refused = failure = ""
        raw: object = None
        # Só ``view.read`` pode recusar com mensagem: um ``ValueError`` do Flet,
        # ao conferir os controles no envio, traz o valor do controle.
        try:
            raw = view.read()
        except ValueError as error:
            refused = str(error) or EMPTY_READ
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            failure = type(error).__name__
        values: dict[str, object] = {}
        if not (refused or failure):
            try:
                values = _options(raw)
            except Exception as error:  # só o tipo, também aqui
                failure = type(error).__name__
        # ``read`` pode ter mudado a tela (mostrar o resultado, marcar erro).
        try:
            self._send()
        except Exception as error:  # controle inválido: a página caiu
            self._fail(error)
            failure = type(error).__name__
        # Fora do ``except``: o traceback guardado não carrega a mensagem.
        if failure:
            raise self._read_failure(failure)
        if refused:
            raise InputError(refused)
        return values

    def _read_failure(self, kind: str) -> RunFailure:
        return RunFailure(
            f"A página do plugin {self._plugin.name} falhou.",
            f"O erro foi do tipo {kind}. Nada foi lido nem gravado.",
        )

    def _send(self) -> None:
        """Envia o corpo ao cliente; sem página (teste), não há o que enviar."""
        try:
            self.body.update()
        except RuntimeError:
            if self.layout._page() is not None:
                raise

    def _fail(self, error: Exception) -> None:
        """Falha ao montar, em ``changed`` ou num controle que o Flet recusa."""
        cause = error.__cause__ if isinstance(error, PluginLoadError) else None
        kind = type(cause or error).__name__
        summary = f"A página do plugin {self._plugin.name} falhou ({kind})."
        # Só texto do host: a mensagem do ``PluginLoadError`` traz a do plugin.
        if isinstance(error, PageContractError):
            summary = f"{summary} {error}"
        elif isinstance(error, PluginLoadError):
            summary = f"{summary} Código: {error.code}."
        self._break(kind, summary)

    def _control_failed(self, kind: str) -> None:
        """Um controle do plugin levantou; a página só quebra uma vez."""
        if self._view is not None:
            summary = f"A página do plugin {self._plugin.name} falhou ({kind})."
            self._break(kind, summary)

    def _break(self, kind: str, summary: str) -> None:
        """Tira o que é do plugin da tela e desliga o Executar; Voltar segue.

        Sem execução, a página inteira vira o aviso; com execução ou resultado,
        os anexos (desativados) e o painel ficam.
        """
        self._view = None
        layout = self.layout
        log = layout.state.log
        if log is None:
            layout.busy.record(RunLog().error(summary), diagnostics=False)
        else:  # a execução em curso escreve no mesmo log: só acrescenta
            log.error(summary)
            layout.result.set_log(log)
        layout.blocked = True
        if layout.busy.reason or layout.runner.started:
            content = self._partial_notice(kind, summary)
            layout.result.actions.hide_retry()
        else:
            content = self._whole_notice(kind, summary)
        plugin_events.mark(content, None)
        self.body.content = content
        with contextlib.suppress(RuntimeError):
            self.body.update()
        layout.busy.set(layout.busy.reason)  # trava também anexos e abas
        layout.refresh()

    def _partial_notice(self, kind: str, summary: str) -> ft.Control:
        """O aviso no lugar da parte do plugin; acompanha o fim da execução."""
        notice = _ErrorNotice(
            self._plugin.name, self._state_detail(kind), self._diagnostics(summary)
        )

        def follow() -> None:
            text = self._state_detail(kind)
            if notice.detail.value != text:
                notice.detail.value = text
                with contextlib.suppress(RuntimeError):
                    notice.detail.update()

        self.layout.on_sync = follow
        return split(
            [notice.box, card("Anexos", self.layout.attachments)],
            card("Resultado", self.layout.result.control),
        )

    def _state_detail(self, kind: str) -> str:
        """O que ainda vale, pelo momento da execução."""
        layout = self.layout
        if layout.busy.running:
            return f"Erro do tipo {kind}. A execução continua."
        if layout.result.kind == "ready":
            return f"Erro do tipo {kind}. Confira o resultado antes de salvar."
        return f"Erro do tipo {kind}."

    def _whole_notice(self, kind: str, summary: str) -> ft.Control:
        """A página inteira vira o aviso: nada foi executado."""
        notice = _ErrorNotice(
            self._plugin.name,
            f"O erro foi do tipo {kind}. Nada foi lido nem gravado. "
            "Reinstale o plugin ou peça uma versão nova.",
            self._diagnostics(summary),
        )
        notice.box.width = ERROR_WIDTH
        return ft.Container(
            content=notice.box, alignment=ft.Alignment.CENTER, expand=True
        )

    def _diagnostics(self, summary: str) -> str:
        state = self.layout.state
        return build_diagnostics(
            tool=self._plugin.name,
            files=state.files,
            sheets=state.selected_sheets,
            formats=self.layout.inputs.formats,
            message=summary,
        )


class _ErrorNotice:
    """Aviso aprovado no ADR 0044: estreito, centralizado e com borda de erro."""

    def __init__(self, name: str, detail: str, diagnostics: str) -> None:
        self._diagnostics = diagnostics
        self._clipboard: ft.Clipboard | None = None
        self._note = ft.Text("", size=theme.FONT_XS, visible=False)
        self.detail = ft.Text(detail, size=theme.FONT_SM, color=theme.palette.MUTED)
        lines: list[ft.Control] = [
            ft.Text(
                f"⚠ A página do plugin {name} falhou.",
                size=theme.FONT_MD,
                weight=ft.FontWeight.BOLD,
            ),
            self.detail,
            ft.TextButton(
                "Copiar diagnóstico",
                icon=ft.Icons.CONTENT_COPY,
                on_click=self._copy,
            ),
            self._note,
        ]
        self.box = ft.Container(
            content=ft.Column(controls=lines, spacing=10, tight=True),
            padding=16,
            bgcolor=theme.palette.SURFACE,
            border=ft.Border.all(1, theme.palette.RED),
            border_radius=12,
        )

    async def _copy(self, event: ft.Event[ft.TextButton]) -> None:
        page = event.page
        try:
            if self._clipboard is None:
                self._clipboard = ft.Clipboard()
                page.services.append(self._clipboard)
            await self._clipboard.set(self._diagnostics)
        except Exception:  # o aviso diz que não copiou
            self._note.value, self._note.color = COPY_FAILED, theme.palette.ERROR_TEXT
        else:
            self._note.value = "Diagnóstico copiado."
            self._note.color = theme.palette.GREEN
        self._note.visible = True
        self._note.update()


def _checked(view: object, used: set[str]) -> PageView:
    """Confere o retorno de ``page`` antes de pô-lo na tela."""
    if not isinstance(view, PageView):
        raise PageContractError("page() não devolveu PageView.")
    if not isinstance(view.control, ft.Control):
        raise PageContractError("PageView.control não é um controle Flet.")
    if not callable(view.read) or not (view.changed is None or callable(view.changed)):
        raise PageContractError("PageView.read ou changed não é uma função.")
    for name in ("attachments", "result"):
        if name not in used:
            raise PageContractError(f"page() não leu ctx.{name}.")
    return view


def _options(values: object) -> dict[str, object]:
    if not isinstance(values, Mapping) or not all(
        isinstance(key, str) for key in values
    ):
        raise TypeError("read() deve devolver um mapeamento com chaves de texto")
    return dict(values)


__all__ = ["PageContext", "PageContractError", "PluginPage"]
