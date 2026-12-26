"""Estado ocupado único da ferramenta, com o registro de log e diagnóstico."""

from typing import TYPE_CHECKING

from xl_utils.shared.log import RunLog, build_diagnostics

if TYPE_CHECKING:
    from xl_utils.ui.components.tool_layout import ToolLayout


class ToolBusy:
    """Um ponto só para “ocupado”, log e diagnóstico (execução, gravação, Drive).

    ``reason`` é ``run``, ``save``, ``pick`` ou ``""`` (livre). Tudo passa
    pelo ``host`` (o ``ToolLayout``) para que os controladores enxerguem o
    mesmo estado.
    """

    def __init__(self, host: ToolLayout) -> None:
        self._host = host
        self.reason = ""

    @property
    def running(self) -> bool:
        return self.reason == "run"

    def set(self, reason: str) -> None:
        """Ocupado bloqueia Executar, a troca de arquivo e de abas.

        Executar e escolher pasta trocam Executar por Cancelar; gravar não se
        cancela.
        """
        host = self._host
        self.reason = reason
        busy = bool(reason)
        # Página de plugin com erro: trocar anexo apagaria o que não se refaz.
        locked = busy or host.blocked
        cancellable = reason in ("run", "pick")
        host._run_button.visible = not cancellable
        host._run_button.disabled = (
            busy or host.inputs.sheet_loading or not host.inputs.ready()
        )
        host._cancel_button.visible = cancellable
        host._cancel_button.disabled = not cancellable
        for control in host.inputs.file_input_controls():
            control.set_busy(locked)
        host.sheet_selector.set_busy(locked)
        host._refresh()

    def record(
        self,
        log: RunLog,
        *,
        error: BaseException | None = None,
        diagnostics: bool = True,
    ) -> None:
        """Guarda o log no estado, mostra no painel e refaz o diagnóstico.

        Só no loop: o log final da thread entra por ``_show_final_log``.
        """
        host = self._host
        host.state.log = log
        host.result.set_log(log)
        if diagnostics:
            host.result.set_diagnostics(self.diagnostics(error))

    def diagnostics(self, error: BaseException | None) -> str:
        host = self._host
        return build_diagnostics(
            tool=host._title,
            files=host.state.files,
            sheets=host.state.selected_sheets,
            formats=host.inputs.formats,
            options=host.state.diagnostic_options(),
            message=host.state.message,
            error=error,
            traceback_text=host.state.error_detail,
        )
