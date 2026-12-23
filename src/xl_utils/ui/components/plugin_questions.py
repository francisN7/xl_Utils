"""Liga a pergunta de um plugin à tela: abre, responde, cancela e falha.

``present`` roda na thread do ``run``; todo o resto, no loop da página. Nenhum
valor de tela ou mensagem de erro do plugin vai para log ou diagnóstico.
"""

import contextlib
from collections.abc import Callable, Sequence
from pathlib import Path

import flet as ft

from xl_utils.core.plugins.custom_screen import CustomAnswer, CustomScreen
from xl_utils.core.plugins.errors import PluginError
from xl_utils.shared.plugins.ui_bridge import PendingAsk
from xl_utils.ui import theme
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.components.plugin_free_area import (
    BOX_MARGIN,
    BOX_PADDING,
    FreeArea,
)
from xl_utils.ui.components.plugin_step import (
    MAX_WIDTH,
    PADDING,
    WIDE_WIDTH,
    PluginStep,
    context_line,
)


class ScreenFailed(PluginError):
    """A tela do plugin falhou; guarda só o tipo do erro."""

    def __init__(self, kind: str) -> None:
        super().__init__("screen_failed", f"A tela do plugin falhou ({kind}).")
        self.kind = kind


class PluginQuestions:
    """Uma pergunta por vez, sobre a página da ferramenta."""

    def __init__(
        self,
        *,
        name: str,
        overlay: OverlayHost,
        page: Callable[[], ft.Page | None],
        files: Callable[[], Sequence[Path]],
    ) -> None:
        self._name = name
        self._overlay = overlay
        self._page = page
        self._known: ft.Page | None = None
        self._files = files
        self._visible = True
        self._screen: CustomScreen | None = None
        self._pending: PendingAsk | None = None
        self.rows: int | None = None
        self.step: PluginStep | None = None
        self.area: FreeArea | None = None
        self.on_waiting: Callable[[bool], None] | None = None

    @property
    def asking(self) -> bool:
        """Há pergunta sem resposta, na tela ou esperando a página."""
        return self._pending is not None and not self._pending.done

    def current_page(self) -> ft.Page | None:
        """A página da janela, lembrada: fora da vista o controle não a alcança."""
        found = self._page()
        if found is not None:
            self._known = found
        return self._known

    def start_run(self) -> None:
        """Zera o contexto da execução anterior e guarda a página."""
        self.rows = None
        self.current_page()

    def set_rows(self, rows: int) -> None:
        """Total de linhas lidas, para o contexto do passo."""
        self.rows = rows

    def present(self, screen: CustomScreen, pending: PendingAsk) -> None:
        """Chamada na thread do ``run``: agenda a tela no loop da página."""
        page = self.current_page()
        if page is None:
            pending.close()
            return
        try:
            page.run_task(self._open, screen, pending)
        except Exception:  # loop encerrando: não deixar a thread presa
            pending.close()

    async def _open(self, screen: CustomScreen, pending: PendingAsk) -> None:
        if pending.done:
            return
        if not isinstance(screen, CustomScreen):
            pending.fail(
                PluginError(
                    "ui_unavailable",
                    "Não dá para perguntar ao usuário: esta versão do app "
                    "ainda não mostra esta tela.",
                )
            )
            return
        if self.asking:
            pending.fail(
                PluginError(
                    "ui_unavailable",
                    "Não dá para perguntar ao usuário: já há uma pergunta aberta.",
                )
            )
            return
        self._screen, self._pending = screen, pending
        if self._visible:
            self._mount()
        else:
            self._notify()

    def set_visible(self, visible: bool) -> None:
        """O app avisa se a página está à vista; a tela só monta à vista."""
        self._visible = visible
        if visible:
            self.current_page()
        if visible and self.asking and self.step is None:
            self._mount()
        self._notify()

    def dismiss(self) -> None:
        """Tira a tela e solta as referências (execução acabou ou abortada)."""
        self._screen = self._pending = None
        self._unmount()
        self._notify()

    def dismiss_from_thread(self) -> None:
        """``dismiss`` pedido pela thread do ``run``."""
        if self._screen is None and self.step is None:
            return
        page = self.current_page()
        if page is None:
            return

        async def close() -> None:
            # Uma pergunta nova pode ter chegado antes deste agendamento.
            if not self.asking:
                self.dismiss()

        with contextlib.suppress(Exception):  # loop encerrando
            page.run_task(close)

    def _notify(self) -> None:
        if self.on_waiting is not None:
            self.on_waiting(self.asking and not self._visible)

    def _width(self) -> float:
        """Largura do miolo: a do passo, sem a moldura da caixa."""
        screen = self._screen
        wide = screen is not None and screen.wide
        limit = WIDE_WIDTH if wide else MAX_WIDTH
        page = self.current_page()
        total = getattr(page, "width", None) or limit + theme.SIDEBAR_WIDTH
        compact = theme.is_compact_width(total)
        bar = theme.SIDEBAR_COMPACT_WIDTH if compact else theme.SIDEBAR_WIDTH
        column = max(0.0, min(float(limit), total - bar) - 2 * PADDING)
        return max(0.0, column - 2 * (BOX_MARGIN + BOX_PADDING + 1))

    def _mount(self) -> None:
        screen = self._screen
        if screen is None or not self.asking:
            return
        failure = ""
        try:
            area = FreeArea(screen, self._name, self._width)
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            failure = type(error).__name__
        if failure:
            self._fail(failure)
            return
        self.area = area
        self.step = PluginStep(
            title=screen.title,
            context=context_line(self._files(), self.rows),
            message=screen.message,
            body=area.control,
            on_cancel=self._cancel_clicked,
            on_continue=self._continue_clicked,
            wide=screen.wide,
        )
        self._overlay.mount(self.step.control)
        self._render()

    def _render(self) -> None:
        """Envia a tela ao cliente; o Flet só valida os controles do plugin aqui."""
        failure = ""
        try:
            self._overlay.show()
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            failure = type(error).__name__
        if failure:
            self._fail(failure)

    def _unmount(self) -> None:
        if self.step is None:
            return
        self.step = self.area = None
        # Solta o controle do plugin.
        self._overlay.mount(ft.Container())
        self._overlay.hide()

    def _fail(self, kind: str) -> None:
        if self._pending is not None:
            self._pending.fail(ScreenFailed(kind))
        self.dismiss()

    def _continue_clicked(self, _event: object = None) -> None:
        pending, step, area = self._pending, self.step, self.area
        if pending is None or pending.done or step is None or area is None:
            return
        refused = failure = ""
        answer = None
        try:
            answer = CustomAnswer(area.view.read())
        except ValueError as error:
            refused = str(error) or "Confira o que foi preenchido."
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            failure = type(error).__name__
        if failure:
            self._fail(failure)
        elif refused:
            step.set_error(refused)
            self._render()
        elif answer is not None:
            self._send(answer)

    def _send(self, answer: CustomAnswer) -> None:
        pending, step = self._pending, self.step
        if pending is None or pending.done or step is None:
            return
        try:
            pending.answer(answer)
        except PluginError:
            step.set_error("Resposta não aceita. Confira os campos.")
            self._render()
            return
        self.dismiss()

    def _cancel_clicked(self, _event: object = None) -> None:
        # O host não sabe o que o plugin guardou: confirma sempre.
        if not self.asking:
            return
        self.confirm(
            "Descartar o que você preencheu?",
            "A execução será cancelada e nenhum arquivo será gravado.",
            stay="Voltar à tela",
            leave="Cancelar execução",
            on_leave=self.cancel,
        )

    def cancel(self) -> None:
        """Fecha sem responder: cancela a execução."""
        if self._pending is not None:
            self._pending.close()
        self.dismiss()

    def confirm(
        self,
        title: str,
        text: str,
        *,
        stay: str,
        leave: str,
        on_leave: Callable[[], None],
        on_stay: Callable[[], None] | None = None,
    ) -> None:
        """Diálogo sobre a janela; sem página, vale como “sair”."""
        page = self.current_page()
        if page is None:
            on_leave()
            return

        def close(action: Callable[[], None] | None) -> None:
            page.pop_dialog()
            if action is not None:
                action()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(title, size=theme.FONT_MD),
                content=ft.Text(text, size=theme.FONT_SM),
                actions=[
                    ft.TextButton(stay, on_click=lambda _event: close(on_stay)),
                    ft.FilledButton(leave, on_click=lambda _event: close(on_leave)),
                ],
            )
        )


__all__ = ["PluginQuestions", "ScreenFailed"]
