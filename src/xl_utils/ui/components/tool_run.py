"""Execução de uma ferramenta: formato, thread de trabalho, log e cancelamento."""

import asyncio
import contextlib
import traceback
from collections.abc import Callable
from typing import TYPE_CHECKING

from xl_utils.core.errors import InputError, WorkbookReadError
from xl_utils.core.mime import FormatCheck
from xl_utils.shared.log import RunLog
from xl_utils.shared.progress import (
    CancelToken,
    NullReporter,
    ProgressEvent,
    ProgressReporter,
)
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.components.tool_inputs import LOADING_DETAIL
from xl_utils.ui.state import ToolState

if TYPE_CHECKING:
    from xl_utils.ui.components.tool_layout import ToolLayout

RunHandler = Callable[
    [ToolState, ResultPanel, ProgressReporter | NullReporter, CancelToken],
    None,
]

NO_RESULT = "A ferramenta terminou sem resultado"


class RunFailure(Exception):
    """Falha com título e texto prontos para o usuário; oferece executar de novo."""

    def __init__(self, title: str, detail: str) -> None:
        super().__init__(f"{title} {detail}")
        self.title = title
        self.detail = detail


class RunController:
    """Executar e Cancelar: o handler roda fora da UI e o log final no loop."""

    def __init__(self, host: ToolLayout, run_handler: RunHandler | None) -> None:
        self._host = host
        self._run_handler = run_handler
        self._token: CancelToken | None = None

    def _run(self, _event=None) -> None:
        # “Executar de novo” não passa por ``ready()``: confere o bloqueio aqui.
        if self._host.busy.reason or self._host.blocked:
            return
        if self._host.inputs.sheet_loading:
            self._host.result.set_info(
                self._host.inputs.loading_status(), LOADING_DETAIL
            )
            return
        checks = self._host.inputs.check_formats()
        blocked = [check for check in checks if not check.identified]
        if blocked:
            self._block_formats(blocked)
            return
        if self._run_handler is None:
            self._host.result.set_info(
                "Ferramenta em migração",
                "A lógica será conectada na sessão desta ferramenta.",
            )
            return
        self._start_run(checks)

    def _start_run(self, checks: list[FormatCheck]) -> None:
        """Começa a execução, seja logo após o formato, seja após confirmar."""
        self._host.inputs.update_summary()
        if not self._prepare():
            return
        self._begin(checks)
        page = self._host._page()
        if page is None or not hasattr(page, "run_task"):
            self._execute_sync()
        else:
            page.run_task(self._execute_async)

    def _prepare(self) -> bool:
        """Lê no loop o que a ferramenta precisa; recusa antes de começar."""
        if self._host.prepare is None:
            return True
        try:
            self._host.prepare()
        except InputError as error:
            self._refuse("Confira a seleção", str(error))
        except RunFailure as error:
            self._refuse(error.title, error.detail, retry=True)
        else:
            return True
        return False

    def _refuse(self, title: str, detail: str, *, retry: bool = False) -> None:
        """Para antes da leitura, com o motivo na tela e no log."""
        self._host.state.fail(detail)
        self._host.result.set_error(
            title, detail, retry=retry and not self._host.blocked
        )
        self._host.busy.record(RunLog().error(f"{title}: {detail}"))

    def _begin(self, checks: list[FormatCheck]) -> None:
        """Prepara o estado e o painel antes de entregar o trabalho à thread."""
        self._token = CancelToken()
        self._host.state.start_run()
        log = RunLog()
        for check in checks:
            if check.diverges:
                log.warning(
                    f"{check.path.name}: conteúdo {check.detected} · "
                    f"nome {check.declared}; lido como {check.effective}"
                )
            else:
                log.info(f"{check.path.name}: lido como {check.effective}")
        log.info(f"Lendo {len(self._host.state.files)} arquivo(s)...")
        self._host.busy.record(log, diagnostics=False)
        self._host.result.set_running(
            f"Executando {len(self._host.state.files)} arquivo(s)..."
        )
        self._host.result.start_progress(len(self._host.state.files))
        self._host.busy.set("run")

    @property
    def started(self) -> bool:
        """Diz se alguma execução já começou nesta página."""
        return self._token is not None

    @property
    def cancelling(self) -> bool:
        """Diz se a execução em curso já recebeu o pedido de parar."""
        token = self._token
        return self._host.busy.running and token is not None and token.cancelled

    def abort(self) -> None:
        """Cancela a execução sem tocar na tela (app fechando, página descartada)."""
        if self._token is not None:
            self._token.cancel()

    def _cancel_clicked(self, _event=None) -> None:
        """Pede a parada cooperativa; o item em curso termina antes.

        Na escolha de pasta, o mesmo botão desiste da pasta (ADR 0018): o
        resultado volta a “pronto para salvar”, sem gravar na raiz.
        """
        if self._host.busy.reason == "pick":
            self._host.drive_flow.cancel_pick()
            return
        if self._host.busy.reason != "run" or self._token is None:
            return
        self._token.cancel()
        self._host._cancel_button.disabled = True
        self._host._summary.value = "Cancelando após o item atual..."
        self._host.result.set_cancelling()
        self._host._refresh()

    def _execute_sync(self) -> None:
        """Executa no próprio loop quando não há página (testes headless)."""
        reporter = ProgressReporter(self._host.result.apply_progress)
        try:
            self._execute(reporter)
        finally:
            self._show_final_log()
            self._finish()

    async def _execute_async(self) -> None:
        """Roda o handler em uma thread e consome os eventos no loop da página."""
        loop = asyncio.get_running_loop()
        events: asyncio.Queue[ProgressEvent] = asyncio.Queue()

        def emit(event: ProgressEvent) -> None:
            with contextlib.suppress(RuntimeError):
                loop.call_soon_threadsafe(events.put_nowait, event)

        def warn(message: str) -> None:
            if self._host.state.log is not None:
                self._host.state.log.warning(message)

        reporter = ProgressReporter(emit, on_error=warn)
        self._host.result.set_dispatcher(loop.call_soon_threadsafe)

        # Só o fim posto aqui encerra o consumo: o plugin pode chamar
        # ``finish()`` e continuar trabalhando.
        last: list[ProgressEvent] = []

        async def execute_and_finish() -> None:
            try:
                await asyncio.to_thread(self._execute, reporter)
            finally:
                reporter.finish()
                last.append(
                    ProgressEvent(
                        kind="finish",
                        total=reporter.total,
                        completed=reporter.completed,
                    )
                )
                events.put_nowait(last[0])

        worker = asyncio.create_task(execute_and_finish())
        try:
            while True:
                event = await events.get()
                self._host.result.apply_progress(event)
                if last and event is last[0]:
                    break
                # Deixa o loop processar a atualização enviada pelo painel antes
                # de consumir o próximo evento; sem isso, lotes rápidos acumulam
                # todos os eventos e a tela só muda no fim.
                await asyncio.sleep(0)
            await worker
        finally:
            self._host.result.set_dispatcher(None)
            # Log final só no loop e depois do ``finish``: na thread ele
            # corria com os eventos ao vivo ainda na fila (linhas repetidas).
            self._show_final_log()
            self._finish()

    def _execute(self, progress: ProgressReporter | NullReporter) -> None:
        """Chama o handler e registra o resultado da execução."""
        progress.start(len(self._host.state.files))
        log = self._host.state.log or RunLog()
        token = self._token or CancelToken()
        failure: BaseException | None = None
        try:
            self._run_handler(  # pyright: ignore[reportOptionalCall]  # run() já checou
                self._host.state, self._host.result, progress, token
            )
        except WorkbookReadError as error:
            failure = error
            self._fail(error, "Não foi possível ler a planilha")
        except InputError as error:
            failure = error
            self._fail(error, "Confira a seleção")
        except RunFailure as error:
            failure = error
            self._host.state.error = str(error)
            self._host.state.error_detail = traceback.format_exc()
            self._host.result.set_error(
                error.title, error.detail, retry=not self._host.blocked
            )
            log.error(str(error))
        except Exception as error:  # mostra qualquer falha na UI
            failure = error
            self._fail(error, "Falha inesperada", include_type=True)
        else:
            if self._host.result.kind == "running":
                self._host.result.set_error(
                    NO_RESULT,
                    "A execução acabou sem mostrar resultado nem erro.",
                )
                log.error(NO_RESULT)
            elif self._host.result.kind == "success":
                log.success(f"Concluído: {self._host.result.status}")
            elif self._host.result.kind == "ready":
                log.success("Pronto para salvar")
            elif self._host.result.kind == "info":
                log.warning(self._host.result.status)
        finally:
            self._host.state.log = log
            self._host.result.set_diagnostics(self._host.busy.diagnostics(failure))

    def _show_final_log(self) -> None:
        if self._host.state.log is not None:
            self._host.result.set_log(self._host.state.log)

    def _finish(self) -> None:
        """Devolve o controle à janela depois da execução."""
        self._host.state.running = False
        self._host.inputs.update_summary()
        self._host.busy.set("")

    def _block_formats(self, failures: list[FormatCheck]) -> None:
        """Para a execução antes da leitura se nenhum formato for identificado."""
        detail = "; ".join(f"{check.path.name}: {check.reason}" for check in failures)
        log = RunLog().error(f"Formato não identificado: {detail}")
        self._host.state.fail(detail)
        self._host.result.set_error("Não foi possível identificar o formato", detail)
        self._host.busy.record(log)

    def _fail(
        self,
        error: BaseException,
        title: str,
        *,
        include_type: bool = False,
    ) -> None:
        """Mostra o título amigável e mantém a mensagem original e o trace."""
        self._host.state.error = str(error)
        self._host.state.error_detail = traceback.format_exc()
        detail = f"{type(error).__name__}: {error}" if include_type else str(error)
        self._host.result.set_error(title, detail or type(error).__name__)
        if self._host.state.log is not None:
            self._host.state.log.error(f"{type(error).__name__}: {error}")
