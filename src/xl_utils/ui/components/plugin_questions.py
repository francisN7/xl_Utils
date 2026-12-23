"""Liga a pergunta de um plugin à tela: abre, responde, cancela e falha.

``present`` roda na thread do ``run``; todo o resto, no loop da página. Nenhum
valor de tela ou mensagem de erro do plugin vai para log ou diagnóstico.
"""

import contextlib
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import flet as ft

from xl_utils.core.plugins.errors import PluginError
from xl_utils.core.plugins.screens import (
    Answer,
    CustomAnswer,
    CustomScreen,
    FormScreen,
    GroupsScreen,
    ReviewScreen,
    Screen,
)
from xl_utils.shared.plugins.ui_bridge import PendingAsk
from xl_utils.ui import theme
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.components.plugin_form import PluginForm
from xl_utils.ui.components.plugin_free_area import (
    BOX_MARGIN,
    BOX_PADDING,
    FreeArea,
)
from xl_utils.ui.components.plugin_groups import PluginGroups
from xl_utils.ui.components.plugin_review import MAX_WIDTH as REVIEW_WIDTH
from xl_utils.ui.components.plugin_review import PluginReview
from xl_utils.ui.components.plugin_step import (
    MAX_WIDTH,
    PADDING,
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
        self._screen: Screen | None = None
        self._pending: PendingAsk | None = None
        self.rows: int | None = None
        self.step: PluginStep | None = None
        self.form: PluginForm | None = None
        self.area: FreeArea | None = None
        self.review: PluginReview | None = None
        self.groups: PluginGroups | None = None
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

    def present(self, screen: Screen, pending: PendingAsk) -> None:
        """Chamada na thread do ``run``: agenda a tela no loop da página."""
        page = self.current_page()
        if page is None:
            pending.close()
            return
        try:
            page.run_task(self._open, screen, pending)
        except Exception:  # loop encerrando: não deixar a thread presa
            pending.close()

    async def _open(self, screen: Screen, pending: PendingAsk) -> None:
        if pending.done:
            return
        known = FormScreen | CustomScreen | ReviewScreen | GroupsScreen
        if not isinstance(screen, known):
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
        elif visible:
            self.resize()
        self._notify()

    def resize(self, width: float | None = None) -> None:
        """A janela mudou: a tabela à vista vira blocos, ou volta, se precisar."""
        view = self.review or self.groups
        if view is None or not self._visible:
            return
        limit = REVIEW_WIDTH if self.review is not None else MAX_WIDTH
        failure = ""
        try:
            changed = view.resize(self._column_width(limit, width))
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            changed, failure = False, type(error).__name__
        if failure:
            self._fail(failure)
        elif changed:
            self._render()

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

    def _column_width(self, limit: int, width: float | None = None) -> float:
        """Largura do passo, sem o preenchimento, limitada a ``limit``."""
        page = self.current_page()
        total = width or getattr(page, "width", None) or limit + theme.SIDEBAR_WIDTH
        compact = theme.is_compact_width(total)
        bar = theme.SIDEBAR_COMPACT_WIDTH if compact else theme.SIDEBAR_WIDTH
        return max(0.0, min(float(limit), total - bar) - 2 * PADDING)

    def _width(self) -> float:
        inner = self._column_width(MAX_WIDTH) - 2 * (BOX_MARGIN + BOX_PADDING + 1)
        return max(0.0, inner)

    def _mount(self) -> None:
        screen = self._screen
        if screen is None or not self.asking:
            return
        self.form = self.area = self.review = self.groups = None
        failure = ""
        try:
            if isinstance(screen, FormScreen):
                self.form = PluginForm(screen, self._form_changed)
                body: ft.Control = self.form.control
            elif isinstance(screen, CustomScreen):
                self.area = FreeArea(screen, self._name, self._width)
                body = self.area.control
            elif isinstance(screen, ReviewScreen):
                self.review = PluginReview(
                    screen,
                    width=self._column_width(REVIEW_WIDTH),
                    refresh=self._render,
                    alive=lambda: self.asking and self.step is not None,
                    on_error=self._fail,
                    on_page=self._scroll_top,
                )
                body = self.review.body
            elif isinstance(screen, GroupsScreen):
                self.groups = PluginGroups(
                    screen,
                    context=context_line(self._files(), None),
                    width=self._column_width(MAX_WIDTH),
                    refresh=self._render,
                    alive=lambda: self.asking and self.step is not None,
                    on_error=self._fail,
                    on_page=self._scroll_top,
                )
                body = self.groups.body
            else:
                return
        except Exception as error:  # só o tipo: a mensagem pode ter célula
            failure = type(error).__name__
        if failure:
            self._fail(failure)
            return
        self.step = PluginStep(
            title=screen.title,
            context=context_line(self._files(), self.rows),
            message=screen.message,
            body=body,
            on_cancel=self._cancel_clicked,
            on_continue=self._continue_clicked,
            **self._step_options(),
        )
        if self.form is not None:
            self.step.set_missing(self.form.missing)
        self._overlay.mount(self.step.control)
        self._render()

    def _step_options(self) -> dict[str, Any]:
        if self.groups is not None:
            return {
                "cancel_label": "Cancelar execução",
                "band": self.groups.band,
                "pager": self.groups.pager,
                "context_control": self.groups.summary,
                "wrap_footer": True,
            }
        if self.review is None:
            return {}
        return {
            "max_width": REVIEW_WIDTH,
            "cancel_label": "Cancelar execução",
            "band": self.review.band,
            "pager": self.review.pager,
        }

    def _scroll_top(self) -> None:
        """Página, filtro ou busca novos começam do alto."""
        page, step = self.current_page(), self.step
        if page is None or step is None:
            return

        async def scroll() -> None:
            with contextlib.suppress(Exception):  # tela já fechada
                await step.scroller.scroll_to(offset=0)

        with contextlib.suppress(Exception):  # loop encerrando
            page.run_task(scroll)

    def _render(self) -> None:
        """Envia a tela ao cliente; o Flet só valida os controles do plugin aqui."""
        if self.groups is not None and self.step is not None:
            self.step.set_continue_label(self.groups.continue_label)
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
        self.step = self.form = self.area = self.review = self.groups = None
        # Solta o controle do plugin e as células.
        self._overlay.mount(ft.Container())
        self._overlay.hide()

    def _form_changed(self) -> None:
        if self.step is None or self.form is None:
            return
        self.step.set_missing(self.form.missing)
        self._render()

    def _fail(self, kind: str) -> None:
        if self._pending is not None:
            self._pending.fail(ScreenFailed(kind))
        self.dismiss()

    def _continue_clicked(self, _event: object = None) -> None:
        pending, step = self._pending, self.step
        if pending is None or pending.done or step is None:
            return
        refused = failure = ""
        answer = None
        try:
            if self.form is not None:
                if self.form.missing:
                    return
                answer = self.form.answer()
            elif self.area is not None:
                answer = CustomAnswer(self.area.view.read())
            elif self.review is not None:
                answer = self.review.answer()
            elif self.groups is not None:
                answer = self.groups.answer()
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
            self._confirm_pending(answer)

    def _confirm_pending(self, answer: Answer) -> None:
        """Revisão com pendências pede confirmação antes de responder."""
        count = self.review.pending_count if self.review is not None else 0
        if not count:
            self._send(answer)
            return
        one = count == 1
        self.confirm(
            "Ainda há 1 linha pendente"
            if one
            else f"Ainda há {count:,} linhas pendentes".replace(",", "."),
            "Ela segue como está para o plugin."
            if one
            else "Elas seguem como estão para o plugin.",
            stay="Voltar à tela",
            leave="Continuar assim mesmo",
            on_leave=lambda: self._send(answer),
        )

    def _send(self, answer: Answer) -> None:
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
        if not self.asking:
            return
        view = self.form or self.review or self.groups
        untouched = view is not None and not view.edited
        if untouched:
            self.cancel()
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
